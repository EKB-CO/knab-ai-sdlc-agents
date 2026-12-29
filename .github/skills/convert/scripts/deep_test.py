#!/usr/bin/env python3
"""Find what the recorded scenarios miss. Every command starts with the slice folder (.conversion/<slice>).

Oracle stage, is the oracle good enough? Both replay all scenarios on the original (JavaScript or TypeScript only):
  deep_test.py coverage <slice dir> --source-cmd "node apps/shop/server.js"
      lists source lines that no scenario reaches
  deep_test.py mutants <slice dir> --source-cmd "node {source}/server.js"
      plants one bug at a time in a temporary copy of the source ({source}) and lists
      the bugs that no scenario notices

Verify stage, does the converted app behave the same beyond the scenarios? Any original that starts here (never .NET):
  deep_test.py probe <slice dir> --source-cmd ... --target-cmd ... --get /items --post /items --json '{"name":"a"}'
      sends what real clients and proxies send. Differences in what the application decides are failures; differences
      in what the framework decides (compression, charsets, header limits, path case) are listed as "transport"
  deep_test.py fuzz <slice dir> --source-cmd ... --target-cmd ... [--seeds 40] [--steps 1000]
      sends the same random session to both apps, made by oracle/fuzz_gen.py (start from templates/fuzz_gen.py)

Commands start from the repository root and get a free port in $PORT or {port}. With a database, give each app its
own scratch database and a --source-reset / --target-reset command; sessions then run one after another.
Results are saved in oracle/ (coverage, mutants) and verify/ or final/ (probe, fuzz: --into) for conv-state.mjs.
Exit codes: 0 nothing found, 2 something found, 1 error.
"""
import argparse
import http.client
import importlib.util
import json
import os
import random
import re
import shutil
import sys
import tempfile
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import unquote, urlparse

sys.dont_write_bytecode = True
import replay
from _common import Slice, digest

CODE = {".js", ".mjs", ".cjs", ".ts", ".mts", ".cts"}
NOT_APP = {"node_modules", "dist", "build", "coverage", "test", "tests", "__tests__", ".git", ".conversion"}


def source_code(sl):
    for folder, dirs, names in os.walk(sl.source):
        dirs[:] = sorted(d for d in dirs if d not in NOT_APP)
        for name in sorted(names):
            path = Path(folder) / name
            if path.suffix in CODE and not re.search(r"\.(test|spec|config|d)\.\w+$", name):
                yield path


def finish(sl, folder, name, data, found):
    print("saved", sl.write_evidence(folder, name, data))
    return 2 if found else 0


# --- coverage -------------------------------------------------------------------

def coverage(sl, args):
    covered, code = {}, {p.resolve(): p for p in source_code(sl)}
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp).resolve()
        # V8 writes coverage only on a normal exit, and the server is stopped by a signal.
        (tmp / "exit.cjs").write_text("process.on('SIGTERM', () => process.exit(0))")
        env = {"NODE_V8_COVERAGE": str(tmp / "v8"), "NODE_OPTIONS": f"--require {tmp / 'exit.cjs'}"}
        for f in replay.scenario_files(sl):
            error = replay.record_scenario(sl, f, args.source_cmd, tmp / f.stem, env=env, reset=args.source_reset)
            if error:
                sys.exit(f"could not run {f.stem}: {error}")
        for report in (tmp / "v8").glob("*.json"):
            data = json.loads(report.read_text())
            for script in data["result"]:
                path = Path(unquote(urlparse(script["url"]).path))
                if not script["url"].startswith("file:") or path not in code:
                    continue
                if script["url"] in data.get("source-map-cache", {}):
                    sys.exit(f"{path} is transpiled, so positions do not match. Measure coverage with c8 instead and record it in oracle/baseline.md.")
                # JavaScript counts UTF-16 units.
                size = len(path.read_text().encode("utf-16-le")) // 2
                hit = bytearray(b"\1" * size)
                for function in script["functions"]:
                    for r in function["ranges"]:  # outer ranges come first
                        a, b = r["startOffset"], min(r["endOffset"], size)
                        hit[a:b] = (b"\1" if r["count"] else b"\0") * (b - a)
                old = covered.get(path, bytes(size))
                covered[path] = bytes(x | y for x, y in zip(old, hit))
    if not covered:
        sys.exit("no coverage recorded; is the source started by node?")
    missed = []
    for path, listed in code.items():
        rel = str(listed.relative_to(sl.source))
        if path not in covered:
            missed.append({"id": f"coverage/{rel}", "code": "file never loaded"})
            continue
        at = 0
        for n, line in enumerate(path.read_text().splitlines(keepends=True), 1):
            units = line.encode("utf-16-le")
            part = covered[path][at:at + len(units) // 2]
            at += len(units) // 2
            text = re.sub(r"//.*", "", line)
            if any(c.isalnum() and not ok for c, ok in zip(text, part)):
                missed.append({"id": f"coverage/{rel}:{n}", "code": line.strip()})
    for m in missed:
        print(f"not reached  {m['id']}  {m['code']}")
    print(f"{len(missed)} lines not reached")
    return finish(sl, "oracle", "coverage", {"scenarios_digest": digest(sl.oracle / "scenarios"), "failures": missed}, missed)


# --- mutants --------------------------------------------------------------------

MUTATIONS = [(re.compile(a), b) for a, b in [
    (r"===", "!=="), (r"!==", "==="), (r"(?<![=<>-])>=", ">"), (r"(?<![<])<=", "<"),
    (r"(?<= )>(?= )", ">="), (r"(?<= )<(?= )", "<="), (r"&&", "||"), (r"\|\|", "&&"),
    (r"(?<= )\+(?= )", "-"), (r"(?<= )-(?= )", "+"), (r"(?<= )\*(?= )", "+"),
    (r"\+=", "-="), (r"-=", "+="), (r"\+\+", "--"),
    (r"\btrue\b", "false"), (r"\bfalse\b", "true"), (r"\b[2-5]\d\d\b", "418"), (r"(?<![\w.])0(?![\w.])", "1"),
    (r"(?<![\w.])1(?![\w.])", "2"), (r"\bawait ", ""), (r"\.toLowerCase\(\)", ""), (r"\.trim\(\)", ""),
    (r"^(\s*)(?:throw|next\()[^;{]*;$", r"\1;"),
]]


def make_mutants(sl):
    for path in source_code(sl):
        lines = path.read_text().splitlines(keepends=True)
        for n, line in enumerate(lines):
            if re.match(r"\s*(//|/?\*|import\b)", line):
                continue
            for pattern, new in MUTATIONS:
                for m in pattern.finditer(line):
                    changed = line[:m.start()] + m.expand(new) + line[m.end():]
                    yield {"id": f"mutant/{path.relative_to(sl.source)}:{n + 1}:{m.start() + 1}:{m[0].strip()[:20]}",
                           "file": path.relative_to(sl.source), "from": line.strip(), "to": changed.strip(),
                           "text": "".join(lines[:n] + [changed] + lines[n + 1:])}


def noticed(sl, mutant, args):
    """Replay the scenarios on a copy of the source until one differs. Returns that scenario."""
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp).resolve() / "source"

        def ignore(folder, names):
            return [n for n in names if n in ("node_modules", ".git", ".conversion")]
        shutil.copytree(sl.source, copy, ignore=ignore)
        for folder, dirs, _ in os.walk(sl.source):
            if "node_modules" in dirs:
                (copy / Path(folder).relative_to(sl.source) / "node_modules").symlink_to(Path(folder).resolve() / "node_modules")
            dirs[:] = [d for d in dirs if d != "node_modules"]
        if mutant:
            (copy / mutant["file"]).write_text(mutant["text"])
        for f in replay.scenario_files(sl):
            out = Path(tmp) / "out"
            error = replay.record_scenario(
                sl, f, args.source_cmd.replace("{source}", str(copy)), out / f.stem, timeout=20, reset=args.source_reset)
            if error or any(d for *_, d in replay.compare_dirs(sl.oracle / "baseline", out, f.stem)):
                return f.stem


def mutants(sl, args):
    if "{source}" not in args.source_cmd:
        sys.exit("--source-cmd must contain {source}, the copy of the source to start")
    control = noticed(sl, None, args)
    if control:
        sys.exit(f"the unchanged source already differs from the baseline in {control}; fix the oracle first")
    chosen = list(make_mutants(sl))
    total = len(chosen)
    if total > args.max:
        chosen = random.Random(0).sample(chosen, args.max)
    with ThreadPoolExecutor(1 if args.source_reset or getattr(args, "target_reset", None) else args.jobs) as pool:
        results = list(pool.map(lambda m: noticed(sl, m, args), chosen))
    survivors = [{k: m[k] for k in ("id", "from", "to")} for m, r in zip(chosen, results) if not r]
    for m in survivors:
        print(f"not noticed  {m['id']}\n    {m['from']}\n    {m['to']}")
    print(f"{len(chosen) - len(survivors)} of {len(chosen)} planted bugs noticed ({total} possible)")
    return finish(sl, "oracle", "mutants", {"scenarios_digest": digest(sl.oracle / "scenarios"), "tested": len(chosen), "possible": total, "failures": survivors}, survivors)


# --- probe ----------------------------------------------------------------------

# What the application itself decides. Everything else a probe sends is answered by the framework.
BUSINESS = {"path /", "path /no-such-path", "unsupported method", "post", "post malformed", "post array", "post null", "post empty"}


def is_business(name, source, target):
    """Must this difference be repaired? Transport differences are only listed: Spring's normal behaviour is fine."""
    if name in BUSINESS:
        return True
    if name.startswith("cors") and any(k.startswith("access-control") for k in source["headers"]):
        return True  # the original configures CORS
    crashed = target["status"] is None or target["status"] >= 500
    return crashed and source["status"] is not None and source["status"] < 500


def probes(get, post, body):
    """(name, request), where a request is a replay.py step."""
    def h(*pairs):
        return {"headers": [list(p) for p in pairs]}
    query = [("brackets", "?ids[]=1"), ("braces", '?f={"a":1}'), ("pipe", "?a=b|c"), ("angle", '?a=<b>"'),
             ("percent", "?a=%ZZ"), ("utf8", "?q=Ã©"), ("10KB", "?q=" + "x" * 10000)]
    for name, q in query:
        yield f"query {name}", {"path": get + q}
    for size in (7, 10, 15):
        yield f"cookie {size}KB", {"path": get, **h(("Cookie", "a=" + "x" * size * 1000))}
    yield "150 headers", {"path": get, **h(*((f"X-H{i}", "v") for i in range(150)))}
    yield "host with underscore", {"path": get, "omit_host": True, **h(("Host", "my_app:3000"))}
    yield "host is a name", {"path": get, "omit_host": True, **h(("Host", "api.example.com"))}
    yield "proxy headers", {"path": get, **h(("X-Forwarded-For", "1.2.3.4"), ("X-Forwarded-Proto", "https"),
                                             ("X-Forwarded-Host", "x.example"))}
    for accept in ("text/html", "application/xml", "foo"):
        yield f"accept {accept}", {"path": get, **h(("Accept", accept))}
    yield "cors get", {"path": get, **h(("Origin", "http://x.example"))}
    yield "cors preflight", {"path": get, "method": "OPTIONS",
                             **h(("Origin", "http://x.example"), ("Access-Control-Request-Method", "POST"))}
    yield "range", {"path": get, **h(("Range", "bytes=0-3"))}
    yield "head", {"path": get, "method": "HEAD"}
    yield "trailing slash", {"path": get + "/"}
    yield "upper case path", {"path": get.upper()}
    yield "double slash", {"path": "/" + get}
    for path in ("/", "/error", "/actuator", "/favicon.ico", "/no-such-path"):
        yield f"path {path}", {"path": path}
    yield "unsupported method", {"path": get, "method": "PATCH"}
    if not post:
        return
    p = {"path": post, "method": "POST"}
    yield "post", {**p, "body": body}
    yield "post charset", {**p, "body": body, "type": "application/json; charset=utf-8"}
    yield "post no type", {**p, "body": body, "type": None}
    yield "post text", {**p, "body": body, "type": "text/plain"}
    yield "post form", {**p, "body": "a=1&b=%ZZ", "type": "application/x-www-form-urlencoded"}
    yield "post multipart without boundary", {**p, "body": "zz", "type": "multipart/form-data"}
    yield "post malformed", {**p, "body": "{bad"}
    yield "post array", {**p, "body": "[]"}
    yield "post null", {**p, "body": "null"}
    yield "post empty", {**p, "body": ""}
    yield "post chunked", {**p, "body": body, "framing": "chunked"}
    yield "post false gzip", {**p, "body": body, **h(("Content-Encoding", "gzip"))}
    yield "post 3MB", {**p, "parts": [['{"a":"', 1], ["x", 3_000_000], ['"}', 1]]}


def probe(sl, args):
    sl.check_jar_is_current(args.target_cmd)
    found, transport, total = [], [], 0
    started = time.time()
    with sl.server(args.source_cmd, args.source_reset) as a, sl.server(args.target_cmd, args.target_reset) as b:
        for name, step in probes(args.get, args.post, args.json):
            step = {"method": "GET", **step}
            x, y = (replay.make_records(*replay.exchange(s.port, step), started)[0] for s in (a, b))
            total += 1
            # Other headers are compared by the scenarios.
            for r in (x, y):
                r["headers"] = {k: v for k, v in r["headers"].items()
                                if k in ("content-type", "location") or k.startswith("access-control")}
            diffs = replay.compare_responses.compare(x, y, replay.CONFIG)["differences"]
            if diffs:
                business = is_business(name, x, y)
                (found if business else transport).append({"id": f"probe/{name}", "differences": diffs[:5]})
                print(f"{'differs  ' if business else 'transport'}  probe/{name}")
                for d in diffs[:5]:
                    print(f"           {d[:200]}")
    print(f"{total - len(found) - len(transport)} of {total} probes match, {len(transport)} differ only in transport (list them in the report, do not repair them)")
    return finish(sl, args.into, "probe", {"target_digest": sl.target_digest(), "total": total, "failures": found, "transport": transport}, found)


# --- fuzz -----------------------------------------------------------------------

def load_generator(sl):
    path = sl.oracle / "fuzz_gen.py"
    if not path.exists():
        sys.exit(f"{path} is missing; start from templates/fuzz_gen.py")
    spec = importlib.util.spec_from_file_location("fuzz_gen", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Client:
    def __init__(self, port):
        self.c = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
        self.started = time.time()

    def send(self, method, path, body, ctype):
        for last in (False, True):
            try:
                self.c.request(method, path, body, {"Content-Type": ctype} if ctype else {})
                r = self.c.getresponse()
                headers = {"content-type": r.getheader("content-type")} if r.getheader("content-type") else {}
                return replay.make_records(r.status, headers, r.read(), self.started)[0]
            except (http.client.HTTPException, OSError) as e:
                # A server may close an idle connection. Only a repeatable request is sent again.
                self.c.close()
                if last or method not in ("GET", "HEAD") and not isinstance(
                        e, (http.client.RemoteDisconnected, BrokenPipeError, ConnectionResetError)):
                    return {"status": None, "headers": {}, "body": type(e).__name__}


def fuzz_seed(sl, module, seed, args):
    clients = []
    try:
        return run_session(sl, module, seed, args, clients)
    finally:
        for client in clients:
            client.c.close()


def run_session(sl, module, seed, args, clients):
    gen, seen, known = module.Generator(seed), Counter(), Counter()
    with sl.server(args.source_cmd, args.source_reset) as a, sl.server(args.target_cmd, args.target_reset) as b:
        clients += [Client(a.port), Client(b.port)]
        for n in range(args.steps):
            request = gen.next()
            x, y = (c.send(*request) for c in clients)
            seen[f"{request[0]} {x['status']}"] += 1
            diffs = replay.compare_responses.compare(x, y, replay.CONFIG)["differences"]
            deviation = diffs and module.known_deviation(request, x, y)
            if deviation:
                known[deviation] += 1
            elif diffs:  # the two apps may have different data from here on
                return n + 1, seen, known, {"id": f"fuzz/{seed}", "step": n + 1, "request": repr(request)[:500],
                                            "source": str(x)[:300], "target": str(y)[:300]}
            gen.learn(request, x["status"], x["body"])
    return args.steps, seen, known, None


def fuzz(sl, args):
    sl.check_jar_is_current(args.target_cmd)
    module = load_generator(sl)
    with ThreadPoolExecutor(1 if args.source_reset or getattr(args, "target_reset", None) else args.jobs) as pool:
        results = list(pool.map(lambda s: fuzz_seed(sl, module, s, args), range(args.first_seed, args.first_seed + args.seeds)))
    found = [r[3] for r in results if r[3]]
    for f in found:
        print(f"differs  {f['id']} step {f['step']}\n    {f['request']}\n    source {f['source']}\n    target {f['target']}")
    requests = sum(r[0] for r in results)
    seen, known = (sum((r[i] for r in results), Counter()) for i in (1, 2))
    print(f"{requests} requests compared, {len(found)} of {args.seeds} sessions differ")
    print("outcomes:", dict(sorted(seen.items())), "known deviations:", dict(known))
    # A deviation that the generator knows still needs its explanation in decisions.md.
    listed = found + [{"id": name, "requests": n} for name, n in known.items()]
    return finish(sl, args.into, "fuzz", {"target_digest": sl.target_digest(), "requests": requests, "outcomes": seen,
                                          "known_deviations": known, "failures": listed}, found)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    for name in ("coverage", "mutants", "probe", "fuzz"):
        p = sub.add_parser(name)
        p.add_argument("slice")
        p.add_argument("--source-cmd", required=True)
        p.add_argument("--source-reset", help="command that restores the scratch database of the original")
        if name in ("probe", "fuzz"):
            p.add_argument("--target-cmd", required=True)
            p.add_argument("--target-reset", help="command that restores the scratch database of the converted app")
            p.add_argument("--into", choices=["verify", "final"], default="verify")
        if name in ("mutants", "fuzz"):
            p.add_argument("--jobs", type=int, default=4)
        if name == "mutants":
            p.add_argument("--max", type=int, default=150, help="test a fixed random sample above this number")
        if name == "probe":
            p.add_argument("--get", required=True, help="path of a GET endpoint that returns 200")
            p.add_argument("--post", help="path of a POST endpoint")
            p.add_argument("--json", default="{}", help="valid body for --post")
        if name == "fuzz":
            p.add_argument("--seeds", type=int, default=40)
            p.add_argument("--first-seed", type=int, default=0)
            p.add_argument("--steps", type=int, default=1000)
    args = ap.parse_args(argv)
    sl = Slice(args.slice)
    sl.check_source_may_start()  # every command here starts the original
    replay.configure(sl)
    return {"coverage": coverage, "mutants": mutants, "probe": probe, "fuzz": fuzz}[args.mode](sl, args)


if __name__ == "__main__":
    sys.exit(main())
