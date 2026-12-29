import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import deep_test
import replay
from _testing import make_slice, set_kind

PY = f'"{sys.executable}"'
GENERATOR = '''
class Generator:
    def __init__(self, seed): self.n = seed
    def next(self):
        self.n += 1
        if self.n % 3: return "POST", "/items", b'{"name":"pen"}', "application/json"
        return "GET", "/items", None, None
    def learn(self, *a): pass

def known_deviation(request, source, target):
    return KNOWN
'''
NODE = """const http = require('http')
let n = 0
http.createServer((req, res) => {
  if (req.url === '/count') {
    n += 1
    res.end(String(n))
    return
  }
  if (req.url === '/unused') {
    res.statusCode = 202
    res.end('never tested')
    return
  }
  res.statusCode = 404
  res.end('no')
}).listen(process.env.PORT)
"""


def run(*args):
    with contextlib.redirect_stdout(io.StringIO()):
        return deep_test.main([str(a) for a in args])


class DifferentialTest(unittest.TestCase):
    def setUp(self):
        self.slice = make_slice()

    def compare(self, mode, bug, *more):
        code = run(mode, self.slice, "--source-cmd", f"{PY} src/server.py", "--target-cmd", f"{PY} out/server.py {bug}", *more)
        return code, json.loads((self.slice / "verify" / f"{mode}.json").read_text())

    def test_probe(self):
        self.assertEqual(0, self.compare("probe", "", "--get", "/items")[0])
        code, evidence = self.compare("probe", "status", "--get", "/items")
        self.assertEqual(2, code)
        self.assertIn("probe/path /no-such-path", [f["id"] for f in evidence["failures"]])

    def test_probe_lists_transport_differences_without_failing(self):
        code, evidence = self.compare("probe", "transport", "--get", "/items")
        self.assertEqual((0, []), (code, evidence["failures"]))
        self.assertIn("probe/upper case path", [d["id"] for d in evidence["transport"]])

    def test_probe_fails_when_only_the_target_breaks_on_a_transport_case(self):
        code, evidence = self.compare("probe", "transport500", "--get", "/items")
        self.assertEqual(2, code)
        self.assertEqual(["probe/upper case path"], [f["id"] for f in evidence["failures"]])

    def test_a_dotnet_original_is_never_started(self):
        set_kind(self.slice, "dotnet-spring")
        touch = f"{PY} -c \"open('started', 'w')\" {{source}}"
        target = ("--target-cmd", f"{PY} out/server.py")
        for mode, more in (("coverage", ()), ("mutants", ()), ("probe", (*target, "--get", "/items")), ("fuzz", target)):
            with self.assertRaisesRegex(SystemExit, "sources/dotnet/oracle.md"):
                run(mode, self.slice, "--source-cmd", touch, *more)
        self.assertFalse((self.slice.parents[1] / "started").exists())

    def test_probe_kinds(self):
        def answer(status=200, **headers):
            return {"status": status, "headers": headers, "body": ""}
        plain, cors = answer(), answer(**{"access-control-allow-origin": "*"})
        self.assertTrue(deep_test.is_business("post malformed", plain, plain))
        self.assertFalse(deep_test.is_business("post false gzip", plain, plain))
        self.assertFalse(deep_test.is_business("cors get", plain, plain))
        self.assertTrue(deep_test.is_business("cors get", cors, plain))

    def test_fuzz(self):
        generator = self.slice / "oracle" / "fuzz_gen.py"
        generator.write_text(GENERATOR.replace("KNOWN", "None"))
        code, evidence = self.compare("fuzz", "", "--seeds", 2, "--steps", 20)
        self.assertEqual((0, 40, []), (code, evidence["requests"], evidence["failures"]))
        code, evidence = self.compare("fuzz", "body", "--seeds", 2, "--steps", 20)
        self.assertEqual((2, 2), (code, len(evidence["failures"])))
        # A known deviation does not stop the session, but conv-state.mjs still asks for its explanation.
        generator.write_text(GENERATOR.replace("KNOWN", "'D-01'"))
        code, evidence = self.compare("fuzz", "body", "--seeds", 1, "--steps", 20)
        self.assertEqual((0, ["D-01"]), (code, [f["id"] for f in evidence["failures"]]))


class OracleTest(unittest.TestCase):
    def setUp(self):
        self.slice = make_slice()
        (self.slice.parents[1] / "src" / "server.js").write_text(NODE)
        steps = [{"tag": "core", "method": "GET", "path": p} for p in ("/count", "/count", "/zzz")]
        (self.slice / "oracle" / "scenarios" / "items.json").write_text(json.dumps({"steps": steps}))
        with contextlib.redirect_stdout(io.StringIO()):
            replay.main(["record", str(self.slice), "--of", "source", "--cmd", "node src/server.js", "--out", "oracle/baseline"])

    def test_coverage_lists_unreached_lines(self):
        self.assertEqual(2, run("coverage", self.slice, "--source-cmd", "node src/server.js"))
        data = json.loads((self.slice / "oracle" / "coverage.json").read_text())
        self.assertEqual(["res.statusCode = 202", "res.end('never tested')", "return"], [f["code"] for f in data["failures"]])

    def test_mutants_lists_only_unnoticed_bugs(self):
        self.assertEqual(2, run("mutants", self.slice, "--source-cmd", "node {source}/server.js"))
        data = json.loads((self.slice / "oracle" / "mutants.json").read_text())
        self.assertLess(len(data["failures"]), data["tested"])
        self.assertEqual({"res.statusCode = 202"}, {f["from"] for f in data["failures"]})


if __name__ == "__main__":
    unittest.main()
