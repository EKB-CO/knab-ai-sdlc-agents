import contextlib
import io
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import replay
from _testing import make_slice, set_kind

PY = f'"{sys.executable}"'


def run(*args):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        code = replay.main([str(a) for a in args])
    return code, out.getvalue()


class ReplayTest(unittest.TestCase):
    def setUp(self):
        self.slice = make_slice()
        self.assertEqual(0, run("record", self.slice, "--of", "source", "--cmd", f"{PY} src/server.py",
                                "--out", "oracle/baseline")[0])

    def replay(self, bug, into="verify"):
        out = f"{into}/run-{bug or 'ok'}"
        self.assertEqual(0, run("record", self.slice, "--of", "target", "--cmd", f"{PY} out/server.py {bug}", "--out", out)[0])
        code, _ = run("compare", self.slice, "--candidate", out, "--into", into)
        return code, json.loads((self.slice / into / "replay-target.json").read_text())

    def test_same_behaviour_matches_and_the_evidence_names_the_code(self):
        code, evidence = self.replay("", into="final")
        self.assertEqual((0, []), (code, evidence["failures"]))
        self.assertEqual(64, len(evidence["target_digest"]))

    def test_planted_status_header_and_body_differences_are_found(self):
        for bug, record, text in (("status", "items/003", "status: 404 != 500"), ("header", "items/001", "header location"),
                                  ("body", "items/001", "$body.name")):
            code, evidence = self.replay(bug)
            self.assertEqual(2, code, bug)
            found = {f["id"]: " ".join(f["differences"]) for f in evidence["failures"]}
            self.assertIn(text, found[record])

    def test_one_scenario_can_be_compared_and_is_never_saved_as_evidence(self):
        scenarios = self.slice / "oracle" / "scenarios"
        (scenarios / "other.json").write_text((scenarios / "items.json").read_text())
        run("record", self.slice, "--of", "source", "--cmd", f"{PY} src/server.py", "--out", "oracle/both")
        for bug, expected in (("", 0), ("body", 2)):
            out = f"verify/items-{bug or 'ok'}"
            run("record", self.slice, "--of", "target", "--cmd", f"{PY} out/server.py {bug}", "--out", out, "--scenario", "items")
            code, printed = run("compare", self.slice, "--baseline", "oracle/both", "--candidate", out, "--scenario", "items")
            self.assertEqual(expected, code)
            self.assertNotIn("other/", printed)
        self.assertFalse((self.slice / "verify" / "replay-target.json").exists())

    def test_old_records_are_not_overwritten(self):
        with self.assertRaises(SystemExit):
            run("record", self.slice, "--of", "source", "--cmd", f"{PY} src/server.py", "--out", "oracle/baseline")

    def test_contract_is_replayed_without_storing_credentials(self):
        exchanges = [{"id": "create", "request": {"method": "POST", "path": "/items", "query": "", "body": {"name": "pen"}}},
                     {"id": "secret", "request": {"method": "GET", "path": "/secret", "headers": {"Authorization": "${REDACTED}"}}}]
        (self.slice / "oracle" / "contract.json").write_text(json.dumps({"exchanges": exchanges}))
        cmd = ("contract", self.slice, "--of", "target", "--cmd", f"{PY} out/server.py")
        code, printed = run(*cmd, "--out", "verify/without.json")
        self.assertEqual(0, code)
        self.assertIn("authorization", printed)
        os.environ["PROBE_TOKEN"] = "t0ken"
        self.addCleanup(os.environ.pop, "PROBE_TOKEN")
        run(*cmd, "--out", "verify/with.json", "--header", "Authorization: Bearer ${PROBE_TOKEN}")
        a, b = (json.loads((self.slice / "verify" / f"{n}.json").read_text())["exchanges"] for n in ("without", "with"))
        self.assertEqual([401, 200], [x[1]["response"]["status"] for x in (a, b)])
        self.assertEqual("/items/1", b[0]["response"]["headers"]["location"])
        text = (self.slice / "verify" / "with.json").read_text()
        self.assertNotIn("t0ken", text)
        self.assertNotIn("s3cret", text)

    def test_a_dotnet_original_is_never_started(self):
        root = self.slice.parents[1]
        touch = f"{PY} -c \"open('started', 'w')\""
        (self.slice / "oracle" / "contract.json").write_text(json.dumps(
            {"exchanges": [{"id": "list", "request": {"method": "GET", "path": "/items"}}]}))
        set_kind(self.slice, "dotnet-spring")
        for mode in ("record", "contract"):
            with self.assertRaisesRegex(SystemExit, "sources/dotnet/oracle.md"):
                run(mode, self.slice, "--of", "source", "--cmd", touch, "--reset", touch, "--out", f"oracle/{mode}")
            self.assertFalse((self.slice / "oracle" / mode).exists())
        self.assertFalse((root / "started").exists())
        self.assertEqual(0, run("contract", self.slice, "--of", "target", "--cmd", f"{PY} out/server.py",
                                "--out", "verify/replay.json")[0])
        set_kind(self.slice, "node-spring")
        self.assertEqual(0, run("record", self.slice, "--of", "source", "--cmd", f"{PY} src/server.py",
                                "--out", "oracle/node")[0])

    def test_reset_runs_before_every_start(self):
        reset = f"{PY} -c \"open('resets', 'a').write('x')\""
        run("record", self.slice, "--of", "source", "--cmd", f"{PY} src/server.py", "--out", "oracle/again", "--reset", reset)
        self.assertEqual("x", (self.slice.parents[1] / "resets").read_text())
        code, printed = run("record", self.slice, "--of", "source", "--cmd", f"{PY} src/server.py", "--out", "oracle/bad",
                            "--reset", f"{PY} -c \"raise SystemExit(3)\"")
        self.assertEqual(1, code)
        self.assertIn("reset command failed", printed)

    def test_a_jar_of_older_code_is_refused(self):
        out = self.slice.parents[1] / "out"
        (out / "build.gradle.kts").write_text("")
        (out / "make.py").write_text("import pathlib; p = pathlib.Path('build/libs'); p.mkdir(parents=True, exist_ok=True); "
                                     "(p / 'app.jar').write_text('jar'); (p / 'app-plain.jar').write_text('no')")
        code, printed = run("build", self.slice, "--cmd", f"{PY} make.py")
        self.assertEqual((0, "built out/build/libs/app.jar\n"), (code, printed))
        sl = replay.Slice(self.slice)
        sl.check_jar_is_current("java -jar out/build/libs/app.jar")
        (out / "server.py").write_text("changed")
        with self.assertRaisesRegex(SystemExit, "not built from the current target code"):
            sl.check_jar_is_current("java -jar out/build/libs/app.jar")

    def test_cookies_are_masked(self):
        self.assertEqual("sid=${REDACTED}; Expires=<future>; Path=/",
                         replay.mask_cookie("sid=abc; Expires=Fri, 01 Jan 2100 00:00:00 GMT; Path=/"))
        self.assertEqual("sid=; Expires=<past>", replay.mask_cookie("sid=; Expires=Thu, 01 Jan 1970 00:00:00 GMT"))

    def test_conv_state_reads_the_evidence(self):
        """The digest written here is the one conv-state.mjs computes."""
        _, evidence = self.replay("")
        script = Path(__file__).parent / "target-digest.mjs"
        done = subprocess.run(["node", str(script), str(self.slice.parents[1] / "out")], capture_output=True, text=True)
        self.assertEqual(done.stdout.strip(), evidence["target_digest"])


if __name__ == "__main__":
    unittest.main()
