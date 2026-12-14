#!/usr/bin/env python3
"""Fetch raw Appian plugin API responses straight to disk (no LLM in the loop).

Read-only by construction: only HTTP GET is ever issued, and every path must
start with an allowed read prefix. Responses are written byte-for-byte, so the
raw evidence is exact. Nothing here interprets the content.

Auth reuses the vendor MCP server's own session handling (BrowserSessionAuth):
a persisted SSO session cookie, or one interactive browser sign-in when none is
valid. Credentials are never read or printed by this script.

Run with the vendor venv interpreter (it has httpx and playwright):

  "<pkg>/Appian MCP Server/.venv/Scripts/python.exe" -I tools/mcp_fetch.py \
      --vendor-src "<pkg>/Appian MCP Server/src" \
      --site https://<host> --plan plan.json --out <dir>

plan.json: [{"name": "interface/<uuid>", "path": "/interfaces/<uuid>",
             "query": {"expand": "..."}}]   (query optional)
Output: <out>/<name>.json plus <out>/fetch-log.json (status, bytes, ms per call).
Allowed read paths include /objects (security, versions, dependents), /data-sources (tables, columns), /web-apis, /portals and /design-objects/ai-skills.
"""
import argparse
import asyncio
import json
import sys
import time
from pathlib import Path

ALLOWED_PREFIXES = (
    "/applications", "/objects", "/interfaces", "/expression-rules", "/constants",
    "/process-models", "/record-types", "/integrations", "/connected-systems",
    "/folders", "/groups", "/sites", "/portals", "/web-apis", "/documents",
    "/data-sources", "/database-tables", "/ai-skills", "/agents", "/robotic-tasks",
    "/design-objects/ai-skills",
)
# Read-only allowlist of tool calls this script may stand in for (docs/mcp/read-only-allowlist.txt): getObjectSecurity, listDatabaseTables,
# listDatabaseTableColumns, getAiSkill, listAiSkills, getPortal, listPortals, getWebApi, listWebApis. GET only; no document-content or document-text call.
DENIED_FRAGMENTS = ("/content", "/text")      # getDocumentContent / getDocumentText: documents are metadata only (decision Q9)
# Business and runtime data is never fetched (V3 privacy rule): record rows (/record-types/{id}/data), group members (/groups/{id}/members),
# process instances, events and variables (/process-models/{id}/processes, /processes/...), tasks. Matched as whole path segments.
DENIED_SEGMENTS = ("data", "members", "processes", "variables", "events", "tasks", "instances")
# Execute-style sub-resources are never fetched even though they are GET-able in places.
DENIED_SUFFIXES = ("/test-cases/run", "/run", "/test")


def _check(path: str) -> None:
    if not path.startswith(ALLOWED_PREFIXES):
        raise ValueError(f"path not in read allowlist: {path}")
    if path.endswith(DENIED_SUFFIXES):
        raise ValueError(f"execute-style path refused: {path}")
    segs = path.split("?")[0].strip("/").split("/")
    if any(sg in DENIED_SEGMENTS for sg in segs[1:]) or segs[0] in DENIED_SEGMENTS:
        raise ValueError(f"business or runtime data is never fetched: {path}")
    if path.startswith("/documents") and any(path.endswith(f) for f in DENIED_FRAGMENTS):
        raise ValueError(f"document content is never fetched (metadata only): {path}")


async def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vendor-src", required=True, help="folder containing lcp_mcp_server")
    ap.add_argument("--site", required=True, help="https://<host> of the Appian site")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--api-path", default="/suite/plugins/servlet/stateless/lcp-api")
    ap.add_argument("--signin-path", default="/suite/")
    ap.add_argument("--username", default=None, help="session folder name, if known")
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--rate-limit", type=float, default=0,
                    help="max requests per second (0 = no limit)")
    ap.add_argument("--skip-events-no-config", action="store_true",
                    help="skip getRecordEventsConfig when the record type response says hasRecordEvents is false")
    a = ap.parse_args()

    sys.path.insert(0, a.vendor_src)
    import httpx
    from lcp_mcp_server.browser_auth import BrowserSessionAuth

    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    for p in plan:
        _check(p["path"])
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    auth = BrowserSessionAuth(base_url=a.site, signin_path=a.signin_path, username=a.username)
    base = a.site.rstrip("/") + a.api_path
    sem = asyncio.Semaphore(a.concurrency)
    rl = a.rate_limit
    last_req = [0.0]  # mutable for closure
    log = []

    async with httpx.AsyncClient(base_url=base, auth=auth, timeout=60.0) as client:
        async def one(p):
            async with sem:
                if rl > 0:
                    # Rate limiting: ensure at most `rl` requests per second
                    now = time.perf_counter()
                    wait = (1.0 / rl) - (now - last_req[0])
                    if wait > 0:
                        await asyncio.sleep(wait)
                    last_req[0] = time.perf_counter()
                t0 = time.perf_counter()
                for attempt in range(3):
                    try:
                        r = await client.get(p["path"], params=p.get("query") or None)
                        if r.status_code == 429:
                            retry_after = int(r.headers.get("retry-after", "5"))
                            await asyncio.sleep(retry_after)
                            continue
                        body = r.content
                        ok = r.status_code == 200
                        st = r.status_code
                        break
                    except Exception as e:
                        if attempt < 2:
                            await asyncio.sleep(2 ** attempt)
                        else:
                            body, ok, st = b"", False, f"EXC {type(e).__name__}"
                ms = int((time.perf_counter() - t0) * 1000)
                f = out / (p["name"] + ".json")
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(body)  # byte-for-byte, even for errors (evidence)
                log.append({"name": p["name"], "path": p["path"], "status": st,
                            "ok": ok, "bytes": len(body), "ms": ms})

        await asyncio.gather(*(one(p) for p in plan))

    # merge with an earlier log in the same folder (a second wave must not erase the first)
    lp = out / "fetch-log.json"
    old = json.loads(lp.read_text(encoding="utf-8")) if lp.exists() else []
    names = {x["name"] for x in log}
    log = [x for x in old if x["name"] not in names] + log
    log.sort(key=lambda x: x["name"])
    lp.write_text(json.dumps(log, indent=1), encoding="utf-8")
    bad = [x for x in log if not x["ok"]]
    print(f"{len(log)} calls, {len(bad)} failed, {sum(x['bytes'] for x in log)} bytes")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
