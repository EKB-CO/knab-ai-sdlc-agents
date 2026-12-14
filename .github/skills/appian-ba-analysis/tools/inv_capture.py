#!/usr/bin/env python3
"""Unified capture entry point for the Appian inventory pipeline.

Usage: python -I inv_capture.py --source auto|export|mcp --dir <path>
          [--site <url>] [--work <work dir>] [--mcp-src <vendor src>] [--app-code <APP>]

Work folder layout (docs/V3-CONTRACT.md section 1.1): <project>/apps/<APP>/work/ with parsed.json, detect.json, briefs.json, the candidate files and
sourceManifest.json (keyed by uuid; with an export AND an MCP source the export manifest is written as sourceManifest.export.json and inv_merge_sources.py
merges both). --app-code is the <APP> of ids and file names (pattern ^[A-Z][A-Z0-9]{1,7}$).

Auto-detects the source (export folder, MCP server, or both), runs the
appropriate capture pipeline, and then runs detect + brief + candidates
to produce a complete work/ directory ready for the agent.

For export sources:
  1. inv_parse.py <export dir> <work>/parsed.json
  2. inv_detect.py <parsed.json> <work>/detect.json --export <export dir>
  3. inv_brief.py <parsed.json> <detect.json> <work>/briefs.json --export <export dir>
  4. inv_candidates.py <export dir> <work>

For MCP sources (requires vendor venv interpreter and --mcp-src):
  1. mcp_fetch.py + inv_mcp_reduce.py + inv_mcp_normalize.py
  2. inv_detect.py on the parsed output
  3. inv_brief.py on the parsed output
  4. inv_candidates.py --capture (stub in Phase 1)

Standard library only.
"""
import sys
import os
import json
import subprocess
import time


def run(cmd, desc):
    print(f"  [{desc}] {' '.join(cmd[:3])}...")
    t0 = time.perf_counter()
    r = subprocess.run(cmd, capture_output=True, text=True)
    ms = int((time.perf_counter() - t0) * 1000)
    if r.returncode != 0:
        print(f"  ERROR ({ms}ms): {r.stderr[:200]}")
    else:
        print(f"  OK ({ms}ms): {r.stdout.strip()[:120]}")
    return r.returncode == 0, ms, r.stdout.strip()


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__); return 2

    source = None
    dir_path = None
    site = None
    work_dir = 'work'
    mcp_src = None
    app_code = ''

    i = 0
    while i < len(a):
        if a[i] == '--source' and i + 1 < len(a):
            i += 1; source = a[i]
        elif a[i] == '--dir' and i + 1 < len(a):
            i += 1; dir_path = a[i]
        elif a[i] == '--site' and i + 1 < len(a):
            i += 1; site = a[i]
        elif a[i] == '--work' and i + 1 < len(a):
            i += 1; work_dir = a[i]
        elif a[i] == '--mcp-src' and i + 1 < len(a):
            i += 1; mcp_src = a[i]
        elif a[i] == '--app-code' and i + 1 < len(a):
            i += 1; app_code = a[i]
        i += 1

    if not dir_path:
        print("ERROR: --dir is required", file=sys.stderr); return 2

    os.makedirs(work_dir, exist_ok=True)

    # Step 1: detect source
    print("=== Step 1: Source detection ===")
    detect_cmd = [sys.executable, '-I', os.path.join(os.path.dirname(__file__), 'inv_source_detect.py'),
                  '--dir', dir_path, '--json']
    if site:
        detect_cmd.extend(['--site', site])
    ok, dur, out = run(detect_cmd, 'detect')
    if not ok:
        print("Source detection failed"); return 1
    try:
        detected = json.loads(out)
    except json.JSONDecodeError:
        print("Could not parse detection output"); return 1
    if 'error' in detected:
        print(f"No source found: {detected['error']}"); return 1

    src_list = detected.get('sources', [])
    print(f"  Detected: {src_list}")
    if detected.get('appianVersion'):
        print(f"  Appian version: {detected['appianVersion']}")
    print(f"  Object count: {detected.get('objectCount', 'unknown')}")
    extra = detected.get('extraDirs', [])
    if extra:
        print(f"  Extra dirs: {extra}")
    oop = detected.get('outOfPackageFiles', [])
    if oop:
        print(f"  Out-of-package files: {len(oop)}")

    if source and source != 'auto' and source not in src_list:
        print(f"ERROR: requested source '{source}' not available (available: {src_list})", file=sys.stderr)
        return 1

    parsed_path = os.path.join(work_dir, 'parsed.json')
    detect_json = os.path.join(work_dir, 'detect.json')
    briefs_json = os.path.join(work_dir, 'briefs.json')

    # Step 2: capture
    use_mcp = 'mcp' in src_list and (source != 'export')
    use_export = 'export' in src_list and (source != 'mcp')

    if use_export:
        app_dir = detected.get('appDir') or os.path.join(dir_path, 'app')
        print(f"\n=== Step 2: Export parse ({app_dir}) ===")
        both = 'mcp' in src_list and source != 'export'
        parse_cmd = [sys.executable, '-I', os.path.join(os.path.dirname(__file__), 'inv_parse.py'),
                     app_dir, parsed_path, '--manifest-out', os.path.join(work_dir, 'sourceManifest.export.json' if both else 'sourceManifest.json')]
        if app_code:
            parse_cmd += ['--app-code', app_code]
        ok, dur, out = run(parse_cmd, 'parse')
        if not ok:
            print("Export parse failed"); return 1

        print(f"\n=== Step 3: Candidate detection ===")
        detect_cmd = [sys.executable, '-I', os.path.join(os.path.dirname(__file__), 'inv_detect.py'),
                      parsed_path, detect_json, '--export', app_dir]
        ok, dur, out = run(detect_cmd, 'detect')

        print(f"\n=== Step 4: Brief generation ===")
        brief_cmd = [sys.executable, '-I', os.path.join(os.path.dirname(__file__), 'inv_brief.py'),
                     parsed_path, detect_json, briefs_json, '--export', app_dir]
        ok, dur, out = run(brief_cmd, 'brief')

        print(f"\n=== Step 5: Pattern/flow candidates ===")
        cand_cmd = [sys.executable, '-I', os.path.join(os.path.dirname(__file__), 'inv_candidates.py'),
                    app_dir, work_dir]
        ok, dur, out = run(cand_cmd, 'candidates')

    elif use_mcp:
        if not site or not mcp_src:
            print("ERROR: MCP capture requires --site and --mcp-src", file=sys.stderr); return 2
        print(f"\n=== Step 2: MCP capture ===")
        print("  MCP capture requires the vendor venv interpreter.")
        print(f"  Run: <vendor venv>/python -I tools/mcp_fetch.py --vendor-src {mcp_src} --site {site} --plan <plan.json> --out <raw dir>")
        print("  (the plan comes from tools/mcp_plan.py: getObjectSecurity for EVERY object, the two database listing calls, web APIs, portals and AI skills)")
        print("  Then: python -I tools/inv_mcp_reduce.py <raw dir> <capture dir>")
        print(f"  Then: python -I tools/inv_mcp_normalize.py <capture dir> {parsed_path} --app-code {app_code or '<APP>'} --manifest-out {os.path.join(work_dir, 'sourceManifest.mcp.json' if use_export else 'sourceManifest.json')}")
        print("  (MCP capture is not automated by inv_capture.py — run these steps manually)")

    print(f"\n=== Done ===")
    print(f"  parsed.json: {parsed_path}")
    for m_ in ('sourceManifest.json', 'sourceManifest.export.json'):
        if os.path.exists(os.path.join(work_dir, m_)):
            print(f"  {m_}: {os.path.join(work_dir, m_)}")
    if os.path.exists(detect_json):
        print(f"  detect.json: {detect_json}")
    if os.path.exists(briefs_json):
        print(f"  briefs.json: {briefs_json}")
    print(f"  Next: the Coordinator reads these files and begins batch analysis.")
    return 0


if __name__ == '__main__':
    sys.exit(main())
