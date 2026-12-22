#!/usr/bin/env python3
"""Differential comparison of two recorded HTTP responses: a baseline (original) and a candidate (converted).

Volatile values (timestamps, generated ids, volatile headers) are normalized by configuration.
It makes no HTTP calls. replay.py and deep_test.py use it. Python standard library only.

Each response is a JSON file:
  {
    "status": 200,
    "headers": {"Content-Type": "application/json"},
    "cookies": {"session": "..."},         # optional
    "body": <parsed JSON value OR string>  # object/array => JSON compare
  }

Normalization config (JSON, via --config) example:
  {
    "ignore_headers": ["date", "server", "x-request-id"],
    "ignore_json_paths": ["$.id", "$.createdAt", "$[*].created_at"],
    "ignore_cookies": ["session"],
    "ignore_body": false
  }
Only the listed paths/headers are normalized; everything else is compared
strictly. An ignored JSON value must keep its type (and date format), and an
ignored cookie must still be set. Never normalize more to hide a real difference.

Exit codes:
  0  responses are equivalent (after normalization)
  2  responses differ (differences printed)
  1  usage / IO / parse error

Examples:
  compare_responses.py --baseline src.json --candidate tgt.json
  compare_responses.py --baseline src.json --candidate tgt.json --config norm.json --json
"""

from __future__ import annotations

import argparse
import copy
import fnmatch
import json
import re
import sys

DATE_TIME = re.compile(r"\d{4}-\d\d-\d\d([T ]\d\d:\d\d.*)?$")


def placeholder(value):
    """Hide a value but keep its JSON type and, for dates, its format."""
    if value is None:
        return None
    if isinstance(value, str) and DATE_TIME.match(value):
        return "<date " + re.sub(r"\d", "9", value) + ">"
    return f"<{type(value).__name__}>"


def eprint(*a):
    print(*a, file=sys.stderr)


def load_json(path: str):
    with open(path) as f:
        return json.load(f)


# --- JSON path normalization -------------------------------------------------
# Supported subset: $.a.b, $.a[0].b, $[*].c, $.a[*].b  (dot + index + [*] wildcard)

def _tokens(path: str) -> list[str]:
    if not path.startswith("$"):
        raise ValueError(f"json path must start with '$': {path}")
    body = path[1:]
    # Turn [n]/[*] into .n / .* then split on dots.
    body = re.sub(r"\[(\*|\d+)\]", r".\1", body)
    return [t for t in body.split(".") if t != ""]


def _apply_norm(node, toks: list[str]):
    """Replace matching leaves by placeholders. Mutates node in place."""
    if not toks:
        return
    tok = toks[0]
    last = len(toks) == 1

    if isinstance(node, dict):
        keys = list(node.keys()) if tok == "*" else ([tok] if tok in node else [])
        for k in keys:
            if last:
                node[k] = placeholder(node[k])
            else:
                _apply_norm(node[k], toks[1:])
    elif isinstance(node, list):
        if tok == "*":
            idxs = range(len(node))
        elif tok.isdigit() and int(tok) < len(node):
            idxs = [int(tok)]
        else:
            idxs = []
        for i in idxs:
            if last:
                node[i] = placeholder(node[i])
            else:
                _apply_norm(node[i], toks[1:])


def normalize_body(body, ignore_paths: list[str]):
    norm = copy.deepcopy(body)
    for p in ignore_paths:
        try:
            _apply_norm(norm, _tokens(p))
        except ValueError as e:
            eprint(f"warning: skipping bad json path {p!r}: {e}")
    return norm


def normalize_headers(headers: dict, ignore: list[str]) -> dict:
    ignore_l = {h.lower() for h in ignore}
    return {k.lower(): v for k, v in (headers or {}).items()
            if k.lower() not in ignore_l}


def normalize_cookies(cookies: dict, ignore: list[str]) -> dict:
    ignore_s = set(ignore or [])
    # An ignored cookie may have any value, but it must still be set.
    return {k: "<ignored>" if k in ignore_s else v for k, v in (cookies or {}).items()}


# --- diffing -----------------------------------------------------------------

def diff_values(a, b, path="$"):
    """Yield human-readable difference strings between two JSON values."""
    if type(a) is not type(b):  # strict: true is not 1, and 100 is not 100.0
        yield f"{path}: type {type(a).__name__} != {type(b).__name__}"
        return
    if isinstance(a, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                yield f"{path}.{k}: missing in baseline"
            elif k not in b:
                yield f"{path}.{k}: missing in candidate"
            else:
                yield from diff_values(a[k], b[k], f"{path}.{k}")
    elif isinstance(a, list):
        if len(a) != len(b):
            yield f"{path}: length {len(a)} != {len(b)}"
        for i in range(min(len(a), len(b))):
            yield from diff_values(a[i], b[i], f"{path}[{i}]")
    else:
        if a != b:
            yield f"{path}: {a!r} != {b!r}"


def compare(baseline: dict, candidate: dict, cfg: dict) -> dict:
    diffs: list[str] = []

    # Status
    if baseline.get("status") != candidate.get("status"):
        diffs.append(f"status: {baseline.get('status')} != {candidate.get('status')}")

    # Headers
    bi = normalize_headers(baseline.get("headers", {}), cfg.get("ignore_headers", []))
    ci = normalize_headers(candidate.get("headers", {}), cfg.get("ignore_headers", []))
    for k in sorted(set(bi) | set(ci)):
        if k not in bi:
            diffs.append(f"header {k}: missing in baseline")
        elif k not in ci:
            diffs.append(f"header {k}: missing in candidate")
        elif bi[k] != ci[k]:
            diffs.append(f"header {k}: {bi[k]!r} != {ci[k]!r}")

    # Cookies
    bc = normalize_cookies(baseline.get("cookies", {}), cfg.get("ignore_cookies", []))
    cc = normalize_cookies(candidate.get("cookies", {}), cfg.get("ignore_cookies", []))
    for k in sorted(set(bc) | set(cc)):
        if bc.get(k) != cc.get(k):
            diffs.append(f"cookie {k}: {bc.get(k)!r} != {cc.get(k)!r}")

    # Body
    if not cfg.get("ignore_body", False):
        ignore_paths = cfg.get("ignore_json_paths", [])
        diffs.extend(diff_values(normalize_body(baseline.get("body"), ignore_paths),
                                 normalize_body(candidate.get("body"), ignore_paths), "$body"))

    return {"equivalent": len(diffs) == 0, "differences": diffs}


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Differential comparison of two recorded HTTP responses.",
        epilog="Exit: 0 equivalent, 2 differ, 1 error.",
    )
    ap.add_argument("--baseline", required=True, help="baseline (original) response JSON")
    ap.add_argument("--candidate", required=True, help="candidate (converted) response JSON")
    ap.add_argument("--config", default=None, help="normalization config JSON")
    ap.add_argument("--json", action="store_true", help="emit JSON result")
    args = ap.parse_args()

    try:
        baseline = load_json(args.baseline)
        candidate = load_json(args.candidate)
        cfg = load_json(args.config) if args.config else {}
    except (OSError, json.JSONDecodeError) as e:
        eprint(f"error: {e}")
        return 1

    result = compare(baseline, candidate, cfg)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        if result["equivalent"]:
            print("EQUIVALENT (after normalization)")
        else:
            print(f"DIFFERENT — {len(result['differences'])} difference(s):")
            for d in result["differences"]:
                print(f"  - {d}")

    return 0 if result["equivalent"] else 2


if __name__ == "__main__":
    sys.exit(main())
