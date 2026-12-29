#!/usr/bin/env python3
"""Record and replay HTTP behaviour of a slice whose original and converted app can be started here.

  replay.py build    <slice dir> [--cmd "./gradlew clean bootJar"]
  replay.py record   <slice dir> --of source --cmd "node apps/shop/server.js" --out oracle/baseline
  replay.py record   <slice dir> --of target --cmd "java -jar services/shop-java/build/libs/app.jar" --out verify/run-1
  replay.py compare  <slice dir> --candidate verify/run-1 [--into verify|final|oracle] [--only core|edge|wire] [-v]
  replay.py contract <slice dir> --of source|target --cmd "..." --out verify/replay.json
                     [--contract oracle/contract.json] [--header 'Authorization: Bearer ${PROBE_TOKEN}']

build builds the target in its folder and notes which code the jars came from; a jar of older code is refused.
record starts a fresh server per scenario, from the repository root, with a free port in $PORT; "{port}" in --cmd
is replaced too. --reset "<command>" runs before every start and must restore the scratch database.
contract sends the requests of a contract.json, in order, to one fresh server and writes a file that
contract-diff.mjs compares (or, with --of source, a recording). Use it when the contract came from a HAR.
A .NET original (kind dotnet-spring) is never started: --of source is refused for it.
--out and --candidate are relative to the slice folder; --out must be new or empty. compare saves
<into>/replay-<source|target>.json, unless --only is used.

Scenarios are oracle/scenarios/*.json: {"steps": [...]}.
Each request gives two records, so that nothing observable is dropped but
framework details cannot drown out contract failures:
  NNN.json       status, parsed body, media type, other headers   (tag: core/edge)
  NNN.wire.json  exact body text, framework headers               (tag: wire)

oracle/normalization.json has the compare_responses.py keys and
  "timestamps": {"createdAt": "<regex>"}  masked only if well-formed and current
  "wire_headers": [...]                   headers that belong to the wire record

Compare exit codes: 0 all match, 2 mismatch, 3 no mismatch but some could not run.

Step fields (scenarios/*.json): tag, method, path (sent byte for byte, latin-1), note;
body as one of json | body (text) | b64 | parts ([[text, repeat], ...]);
type (Content-Type; default application/json with a body, null omits it);
framing (length | chunked | none); headers ([[name, value], ...]; ${NAME} comes
from the environment); omit_host. Cookie values are never stored.
Instead of a request, a step may be:
  parallel: [{count, ...request}]  sent at once, recorded as a tally of outcomes
            (tally: "message" or "status"); the ids returned must be distinct
  totals:   {path: [fields]}       count, sorted ids and field sums of a list
"""
import argparse
import base64
import hashlib
import http.client
import json
import re
import shlex
import socket
import subprocess
import sys
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlencode

sys.dont_write_bytecode = True
import compare_responses
from _common import Slice, expand, file_hash, read_json

REDACTED = "${REDACTED}"
CONFIG = {}
TIMESTAMPS = []


def configure(sl):
    """Load the normalization of a slice."""
    CONFIG.clear()
    CONFIG.update({"wire_headers": ["date", "etag", "x-powered-by", "server", "content-length", "transfer-encoding",
                                    "connection", "keep-alive"],
                   "ignore_headers": ["date"], **(read_json(sl.oracle / "normalization.json") or {})})
    TIMESTAMPS[:] = [re.compile(r'("%s":\s*")(%s)"' % (re.escape(k), p))
                     for k, p in CONFIG.get("timestamps", {}).items()]


# --- HTTP ---------------------------------------------------------------------

def build_request(step, port):
    if "json" in step:
        body = json.dumps(step["json"], ensure_ascii=False).encode()
    elif "body" in step:
        body = step["body"].encode()
    elif "b64" in step:
        body = base64.b64decode(step["b64"])
    elif "parts" in step:
        body = b"".join(text.encode() * n for text, n in step["parts"])
    else:
        body = None
    headers = [] if step.get("omit_host") else [("Host", f"localhost:{port}")]
    ctype = step.get("type", None if body is None else "application/json")
    if ctype is not None:
        headers.append(("Content-Type", ctype))
    framing = step.get("framing", "none" if body is None else "length")
    body = body or b""
    if framing == "length":
        headers.append(("Content-Length", str(len(body))))
    elif framing == "chunked":
        headers.append(("Transfer-Encoding", "chunked"))
        body = (b"%x\r\n%s\r\n" % (len(body), body) if body else b"") + b"0\r\n\r\n"
    headers += [(k, expand(v)) for k, v in step.get("headers", [])]
    head = f"{step['method']} {step['path']} HTTP/1.1\r\n"
    head += "".join(f"{k}: {v}\r\n" for k, v in headers)
    return head.encode("latin-1") + b"\r\n" + body


def mask_cookie(cookie):
    """Keep name and attributes of a Set-Cookie header, not its value or exact expiry."""
    cookie = re.sub(r"^([^=;]+)=[^;]+", lambda m: f"{m[1]}={REDACTED}", cookie)

    def when(m):
        try:
            at = parsedate_to_datetime(m[2])
        except (TypeError, ValueError):
            return m[0]
        at = at if at.tzinfo else at.replace(tzinfo=timezone.utc)
        return m[1] + ("<future>" if at > datetime.now(timezone.utc) else "<past>")
    return re.sub(r"(?i)(expires=)([^;]+)", when, cookie)


def exchange(port, step, barrier=None):
    """Return (status, headers, body). Raises ConnectionRefusedError if the server is gone."""
    request = build_request(step, port)
    with socket.create_connection(("127.0.0.1", port), timeout=30) as s:
        if barrier:
            barrier.wait(30)
        try:
            s.sendall(request)
        except OSError:
            pass  # the server may answer before reading a whole oversized body
        try:
            r = http.client.HTTPResponse(s, method=step["method"])
            r.begin()
            raw = r.read()
        except (OSError, http.client.HTTPException) as e:
            return None, {}, f"<no response: {type(e).__name__}>".encode()
        headers = {}
        for k, v in r.getheaders():
            k = k.lower()
            v = mask_cookie(v) if k == "set-cookie" else v
            headers[k] = f"{headers[k]}, {v}" if k in headers else v
        return r.status, headers, raw


# --- recording ----------------------------------------------------------------

def make_records(status, headers, raw, started):
    text = raw.decode("utf-8", "backslashreplace")
    now = time.time()

    def mask(m):
        # Only a well-formed timestamp taken during this scenario is masked.
        at = datetime.fromisoformat(m[2].replace("Z", "+00:00")).timestamp()
        return m[1] + '<now>"' if started - 1 <= at <= now + 1 else m[0]

    masked = text
    for pattern in TIMESTAMPS:
        masked = pattern.sub(mask, masked)
    headers = dict(headers)
    if masked != text and "etag" in headers:
        sha = base64.b64encode(hashlib.sha1(raw).digest()).decode()[:27]
        if headers["etag"] == f'W/"{len(raw):x}-{sha}"':
            headers["etag"] = f'W/"{len(raw):x}-<sha1 of body>"'
    ctype = headers.get("content-type")
    body = masked
    if ctype and "json" in ctype:
        try:
            # 100.0 or 1e+21 must not compare equal to an integer.
            body = json.loads(masked, parse_float=lambda s: f"<number {s}>")
        except ValueError:
            pass
    wire = {k: v for k, v in headers.items() if k in CONFIG["wire_headers"]}
    contract = {k: v for k, v in headers.items() if k not in wire}
    if ctype:
        contract["content-type"] = ctype.split(";")[0].strip().lower()
        wire["content-type"] = ctype
    return ({"status": status, "headers": contract, "body": body},
            {"status": status, "headers": wire, "body": masked})


def run_parallel(port, step):
    requests = [r for group in step["parallel"] for r in [group] * group["count"]]
    barrier = threading.Barrier(len(requests))
    results = [None] * len(requests)

    def worker(i):
        try:
            results[i] = exchange(port, requests[i], barrier)
        except Exception as e:  # a lost request must show up in the tally
            results[i] = (None, {}, type(e).__name__.encode())

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(len(requests))]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    tally, ids = Counter(), []
    for status, _, raw in results:
        try:
            body = json.loads(raw)
        except ValueError:
            body = {}
        if status == 201:
            ids.append(body.get("id"))
        message = body.get("error") if step.get("tally") != "status" else None
        tally[f"{status} {message}" if message else str(status)] += 1
    return {"status": None, "headers": {},
            "body": {"outcomes": dict(sorted(tally.items())),
                     "distinct_created_ids": len(set(ids)) == len(ids)}}


def run_totals(port, step):
    out = {}
    for path, fields in step["totals"].items():
        _, _, raw = exchange(port, {"method": "GET", "path": path})
        items = json.loads(raw)
        out[path] = {"count": len(items), "ids": sorted(i["id"] for i in items),
                     **{f"sum({f})": sum(i[f] for i in items) for f in fields}}
    return {"status": None, "headers": {}, "body": out}


def run_steps(port, steps, out, started):
    for n, step in enumerate(steps, 1):
        label = {"request": step.get("label") or f"{step['method']} {step['path'][:80]}",
                 "note": step.get("note", "")}
        wire = None
        if "parallel" in step:
            record = run_parallel(port, step)
        elif "totals" in step:
            record = run_totals(port, step)
        else:
            record, wire = make_records(*exchange(port, step), started)
        (out / f"{n:03d}.json").write_text(json.dumps({"tag": step["tag"], **label, **record}, indent=1))
        if wire:
            (out / f"{n:03d}.wire.json").write_text(json.dumps({"tag": "wire", **label, **wire}, indent=1))


# --- commands -------------------------------------------------------------------

def scenario_files(sl, names=None):
    return [f for f in sorted((sl.oracle / "scenarios").glob("*.json")) if not names or f.stem in names]


def record_scenario(sl, file, cmd, dest, timeout=60, env=None, reset=None):
    """Replay one scenario on a fresh server. Returns an error message or None."""
    dest.mkdir(parents=True)
    with open(dest / "server.log", "wb") as log:
        started = time.time()
        try:
            with sl.server(cmd, reset, timeout=timeout, log=log, env=env) as server:
                run_steps(server.port, json.loads(file.read_text())["steps"], dest, started)
        except Exception as e:
            return f"{type(e).__name__}: {e} (see {dest / 'server.log'})"


def compare_dirs(base, cand, scenario="*"):
    """Yield (record name, metadata, outcome, differences)."""
    names = {p.relative_to(d) for d in (base, cand) for p in d.glob(f"{scenario}/*.json")}
    for name in sorted(names):
        a, b = read_json(base / name), read_json(cand / name)
        if a is None or b is None:
            diffs = ["no baseline record" if a is None else "no candidate record"]
            yield str(name.with_suffix("")), a or b, "could-not-run", diffs
        else:
            diffs = compare_responses.compare(a, b, CONFIG)["differences"]
            yield str(name.with_suffix("")), a, "mismatch" if diffs else "match", diffs


def new_output(sl, name):
    out = sl.dir / name
    if out.is_file() or out.exists() and any(out.iterdir()):
        sys.exit(f"{out} already exists; use a new name so that old records cannot be compared")
    return out


def build(sl, args):
    done = subprocess.run(shlex.split(args.cmd), cwd=sl.target)
    if done.returncode:
        return 1
    jars = [p for p in sorted(sl.target.glob("**/build/libs/*.jar")) if not p.name.endswith("-plain.jar")]
    if not jars:
        sys.exit("the build made no jar in build/libs")
    (sl.dir / "build.json").write_text(json.dumps(
        {"cmd": args.cmd, "target_digest": sl.target_digest(), "jars": [file_hash(p) for p in jars]}, indent=1))
    for p in jars:
        print("built", p.relative_to(sl.root))
    return 0


def record(sl, args):
    if args.of == "source":
        sl.check_source_may_start()
    files = scenario_files(sl, args.scenario)
    if not files:
        sys.exit(f"no such scenario in {sl.oracle / 'scenarios'}")
    out = new_output(sl, args.out)
    run = {"of": args.of, "cmd": args.cmd}
    if args.of == "target":
        sl.check_jar_is_current(args.cmd)
        run["target_digest"] = sl.target_digest()
    out.mkdir(parents=True, exist_ok=True)
    (out / "run.json").write_text(json.dumps(run))
    failed = 0
    for f in files:
        error = record_scenario(sl, f, args.cmd, out / f.stem, args.timeout, reset=args.reset)
        failed += bool(error)
        print(f"could not run  {f.stem}: {error}" if error else f"recorded       {f.stem}")
    return 1 if failed else 0


def compare(sl, args):
    base, cand = sl.dir / args.baseline, sl.dir / args.candidate
    for folder in (base, cand):
        if not folder.is_dir():
            sys.exit(f"{folder} does not exist")
    counts = {t: Counter() for t in ("core", "edge", "wire")}
    failures = []
    for name, meta, outcome, diffs in compare_dirs(base, cand):
        if args.only and meta["tag"] != args.only or args.scenario and Path(name).parts[0] not in args.scenario:
            continue
        counts[meta["tag"]][outcome] += 1
        if diffs:
            failures.append({"id": name, "tag": meta["tag"], "outcome": outcome, "differences": diffs[:5]})
        if diffs or args.verbose:
            print(f"{outcome:14}{meta['tag']:5} {name}  {meta['request']}  {meta['note']}".rstrip())
            for d in diffs:
                print(f"                 {d[:300]}")
    total = sum(counts.values(), Counter())
    if not total:
        sys.exit("no records found")
    print(f"\n{'tag':6}{'match':>8}{'mismatch':>10}{'could-not-run':>15}")
    for tag, c in counts.items():
        if not args.only or tag == args.only:
            print(f"{tag:6}{c['match']:8}{c['mismatch']:10}{c['could-not-run']:15}")
    run = read_json(cand / "run.json")
    if run and not args.only and not args.scenario:
        print("saved", sl.write_evidence(args.into, f"replay-{run['of']}", {**run, "counts": counts, "failures": failures}))
    return 2 if total["mismatch"] else 3 if total["could-not-run"] else 0


def contract_step(request, extra):
    """A contract.json request as a step. Redacted credentials are replaced by --header, or left out."""
    query = request.get("query") or ""
    if isinstance(query, dict):
        query = urlencode(query, doseq=True)
    query = query.lstrip("?")
    headers = {k.lower(): v for k, v in (request.get("headers") or {}).items()}
    redacted = [k for k, v in headers.items() if REDACTED in str(v)]
    missing = [k for k in redacted if k not in extra]
    for k in redacted:
        headers.pop(k)
        if k in extra:
            headers[k] = extra[k]
    for k in ("host", "content-length", "transfer-encoding", "connection"):
        headers.pop(k, None)
    step = {"method": request["method"], "path": request["path"] + (f"?{query}" if query else "")}
    body = request.get("body")
    if body is not None:
        step["body" if isinstance(body, str) else "json"] = body
    step["type"] = headers.pop("content-type", None if body is None else "application/json")
    step["headers"] = [[k, str(v)] for k, v in headers.items()]
    return step, missing


def contract(sl, args):
    if args.of == "source":
        sl.check_source_may_start()
    out = new_output(sl, args.out)
    data = read_json(sl.dir / args.contract)
    if not data or not data.get("exchanges"):
        sys.exit(f"{sl.dir / args.contract} has no exchanges")
    result = {"schema": 1, "of": args.of, "exchanges": []}
    if args.of == "target":
        sl.check_jar_is_current(args.cmd)
        result["target_digest"] = sl.target_digest()
    extra = {}
    for header in args.header or []:
        name, _, value = header.partition(":")
        extra[name.strip().lower()] = value.strip()
    out.parent.mkdir(parents=True, exist_ok=True)
    left_out = set()
    with open(out.with_suffix(".server.log"), "wb") as log, \
            sl.server(args.cmd, args.reset, timeout=args.timeout, log=log) as server:
        for one in data["exchanges"]:
            step, missing = contract_step(one["request"], extra)
            left_out.update(missing)
            status, headers, raw = exchange(server.port, step)
            text = raw.decode("utf-8", "backslashreplace")
            ctype = headers.get("content-type")
            try:
                body = json.loads(text) if ctype and "json" in ctype else text
            except ValueError:
                body = text
            result["exchanges"].append({"id": one["id"], "request": one["request"], "response": {
                "status": status, "content_type": ctype,
                "headers": {k: v for k, v in headers.items() if k not in CONFIG["wire_headers"] and k != "content-type"},
                "body": body}})
    out.write_text(json.dumps(result, indent=1, ensure_ascii=False))
    if left_out:
        print(f"sent without redacted headers: {', '.join(sorted(left_out))} (give them with --header)")
    print(f"saved {out}: {len(result['exchanges'])} exchanges")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    b = sub.add_parser("build")
    b.add_argument("slice")
    b.add_argument("--cmd", default="./gradlew clean bootJar", help="build command, run in the target folder")
    r = sub.add_parser("record")
    k = sub.add_parser("contract")
    for p in (r, k):
        p.add_argument("slice")
        p.add_argument("--of", required=True, choices=["source", "target"], help="which app the command starts")
        p.add_argument("--cmd", required=True, help="server start command")
        p.add_argument("--out", required=True)
        p.add_argument("--reset", help="command that restores the scratch database before every start")
        p.add_argument("--timeout", type=float, default=60, help="seconds to wait for readiness")
    r.add_argument("--scenario", action="append", help="run only this scenario (repeatable)")
    k.add_argument("--contract", default="oracle/contract.json")
    k.add_argument("--header", action="append", help="value for a redacted request header (repeatable)")
    c = sub.add_parser("compare")
    c.add_argument("slice")
    c.add_argument("--candidate", required=True)
    c.add_argument("--baseline", default="oracle/baseline")
    c.add_argument("--into", choices=["verify", "final", "oracle"], default="verify")
    c.add_argument("--only", choices=["core", "edge", "wire"])
    c.add_argument("--scenario", action="append", help="compare only this scenario (repeatable); nothing is saved")
    c.add_argument("-v", "--verbose", action="store_true", help="also list matches")
    args = ap.parse_args(argv)
    sl = Slice(args.slice)
    configure(sl)
    return {"build": build, "record": record, "compare": compare, "contract": contract}[args.mode](sl, args)


if __name__ == "__main__":
    sys.exit(main())
