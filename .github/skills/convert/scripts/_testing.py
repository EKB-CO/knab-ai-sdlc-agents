"""Two small servers and a slice around them, for the Python tests."""
import json
import tempfile
from pathlib import Path

SERVER = '''
import json, os, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
BUG = sys.argv[1] if len(sys.argv) > 1 else ""
items = []

class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(self, *a): pass
    def send(self, status, value, headers=()):
        raw = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        for k, v in headers: self.send_header(k, v)
        self.end_headers()
        self.wfile.write(raw)
    def do_GET(self):
        if self.path == "/items": return self.send(200, items)
        if self.path == "/secret":
            ok = self.headers.get("Authorization") == "Bearer t0ken"
            return self.send(200 if ok else 401, {}, [("Set-Cookie", "sid=s3cret; Path=/")])
        if self.path == "/ITEMS" and BUG.startswith("transport"):
            return self.send(500 if BUG == "transport500" else 200, items)
        self.send(500 if BUG == "status" else 404, {"error": "not found"})
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        item = {"id": len(items) + 1, "name": body["name"].upper() if BUG == "body" else body["name"]}
        items.append(item)
        where = "/item/" if BUG == "header" else "/items/"
        self.send(201, item, [("Location", where + str(item["id"]))])

HTTPServer(("127.0.0.1", int(os.environ["PORT"])), H).serve_forever()
'''

STEPS = [{"tag": "core", "method": "POST", "path": "/items", "json": {"name": "pen"}},
         {"tag": "core", "method": "GET", "path": "/items"},
         {"tag": "edge", "method": "GET", "path": "/nope"}]


def set_kind(folder, kind):
    file = folder / "run.json"
    file.write_text(json.dumps({**json.loads(file.read_text()), "kind": kind}))


def make_slice():
    root = Path(tempfile.mkdtemp()).resolve()
    folder = root / ".conversion" / "demo"
    (folder / "oracle" / "scenarios").mkdir(parents=True)
    (folder / "run.json").write_text(json.dumps(
        {"source": {"repo_root": ".", "path": "src"}, "target": {"path": "out"}}))
    for name in ("src", "out"):
        (root / name).mkdir()
        (root / name / "server.py").write_text(SERVER)
    (folder / "oracle" / "scenarios" / "items.json").write_text(json.dumps({"steps": STEPS}))
    return folder
