"""Shared by replay.py and deep_test.py: the slice, evidence files, running servers."""
import hashlib
import http.client
import json
import os
import re
import shlex
import signal
import socket
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
NEVER_STARTED = {"dotnet-spring"}  # kinds whose original is only read; their contract comes from recordings or the code


def read_json(path):
    try:
        return json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None


def digest(folder):
    """Identifies the code in a folder. One implementation, shared with conv-state.mjs."""
    done = subprocess.run(["node", str(HERE / "target-digest.mjs"), str(folder)], capture_output=True, text=True)
    return done.stdout.strip() or None


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def expand(text):
    """Replace ${NAME} from the environment. A missing variable is an error that names it."""
    def value(m):
        if not os.environ.get(m[1]):
            raise ValueError(f"environment variable {m[1]} is not set")
        return os.environ[m[1]]
    return re.sub(r"\$\{(\w+)\}", value, text)


class Slice:
    """The paths of one conversion slice, from .conversion/<slice>/run.json."""

    def __init__(self, folder):
        self.dir = Path(folder).resolve()
        run = read_json(self.dir / "run.json")
        if run is None:
            sys.exit(f"error: {self.dir / 'run.json'} is missing or not JSON")
        self.root = self.dir.parents[1]  # the repository that holds .conversion/
        self.kind = run.get("kind")
        source, target = run.get("source", {}), run.get("target", {})
        self.source = self.root / source.get("repo_root", ".") / source.get("path", "")
        self.target = self.root / target["path"] if target.get("path") else None
        self.oracle = self.dir / "oracle"

    def check_source_may_start(self):
        """Stop before anything runs when the original of this kind is never started."""
        if self.kind in NEVER_STARTED:
            sys.exit(f"error: the original of a {self.kind} slice is never started. Take the contract from recordings or "
                     "from the code: sources/dotnet/oracle.md of the java-spring-conversion skill.")

    def target_digest(self):
        found = self.target and digest(self.target)
        if not found:
            sys.exit("error: target.path in run.json is empty or has no files")
        return found

    def write_evidence(self, folder, name, data):
        """Save <slice>/<folder>/<name>.json, which conv-state.mjs reads."""
        path = self.dir / folder / f"{name}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        path.write_text(json.dumps({"at": at, **data}, indent=1))
        return path

    def check_jar_is_current(self, cmd):
        """Stop if a .jar in the command was not built from the current target code."""
        for arg in shlex.split(cmd):
            if arg.endswith(".jar"):
                built = read_json(self.dir / "build.json") or {}
                jar = self.root / arg
                if (not jar.is_file() or built.get("target_digest") != self.target_digest()
                        or file_hash(jar) not in built.get("jars", [])):
                    sys.exit(f"error: {arg} was not built from the current target code. Run replay.py build first.")

    def server(self, cmd, reset=None, **options):
        """A fresh server; reset is a command that restores its database first."""
        if reset:
            done = subprocess.run(shlex.split(reset), cwd=self.root, capture_output=True, text=True)
            if done.returncode:
                raise RuntimeError(f"reset command failed: {(done.stderr or done.stdout)[-300:]}")
        return Server(cmd, cwd=self.root, **options)


# --- servers --------------------------------------------------------------------

class Server:
    """Runs a start command on a free port, given in $PORT and as {port}."""

    def __init__(self, cmd, timeout=60, log=subprocess.DEVNULL, env=None, cwd=None):
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            self.port = s.getsockname()[1]
        self.deadline = time.time() + timeout
        self.proc = subprocess.Popen(
            [a.replace("{port}", str(self.port)) for a in shlex.split(cmd)],
            env={**os.environ, **(env or {}), "PORT": str(self.port)}, cwd=cwd,
            stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)

    def __enter__(self):
        try:
            while time.time() < self.deadline:
                if self.proc.poll() is not None:
                    raise RuntimeError(f"server exited with code {self.proc.returncode} before it was ready")
                try:
                    c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
                    c.request("GET", "/")
                    c.getresponse().read()
                    c.close()
                    return self
                except (OSError, http.client.HTTPException):
                    time.sleep(0.05)
            raise RuntimeError("server was not ready in time")
        except BaseException:
            self.stop()
            raise

    def __exit__(self, *_):
        self.stop()

    def stop(self):
        for sig in (signal.SIGTERM, signal.SIGKILL):
            try:
                os.killpg(self.proc.pid, sig)
            except OSError:
                pass  # group already gone
            try:
                self.proc.wait(5)
                return
            except subprocess.TimeoutExpired:
                pass
