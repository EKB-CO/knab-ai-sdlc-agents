import contextlib
from copy import deepcopy
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import StringIO
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from threading import Thread
import unittest

import qa


class QaTest(unittest.TestCase):
    def setUp(self):
        project = tempfile.TemporaryDirectory()
        self.addCleanup(project.cleanup)
        self.project = Path(project.name).resolve()
        self.app = self.project / "apps/DEMO"
        self.qa = self.app / "qa"
        self.story = "DEMO-US-B-01.01"
        self.sid = "SC-DEMO-0001"
        qa.write(self.app / "stories/index.json",
                 {"stories": [{"id": self.story, "status": "ready"},
                              {"id": "DEMO-US-B-01.02", "status": "draft"}]})
        self.story_md = self.app / "stories/DEMO-stories-behavior.md"
        qa.write(self.story_md, "### B-US-01.01  Confirm a lookup\n")
        inv = self.app / "inventory.json"
        registry = self.project / "registry/known-issues.json"
        qa.write(inv, {"schemaVersion": "3.0", "businessRules": [{"id": "BR-001"}, {"id": "BR-002"}]})
        qa.write(registry, {"knownIssues": [{"code": "KI-001"}]})
        handoff = {
            "schemaVersion": "1.0", "application": "DEMO",
            "verification": {"passed": True, "status": "complete"},
            "stories": {"index": "stories/index.json", "paths": ["stories/DEMO-stories-behavior.md"]},
            "inventory": {"path": "inventory.json", "hash": qa.digest(inv)},
            "registry": {"path": "../../registry/known-issues.json", "hash": qa.digest(registry)},
        }
        qa.write(self.app / "handoff.json", handoff)
        basis = qa.release(self.project, "DEMO", self.app)["basis"]
        self.row = {"id": self.sid, "title": "Confirm a lookup", "storyIds": [self.story],
                    "inventoryIds": ["BR-001"], "knownIssueIds": ["KI-001"],
                    "kind": "contract", "confidence": "high", "actor": "Clerk", "fixture": "sample",
                    "steps": {"Given": ['I open "Lookup"'], "When": ['I choose "Find"'],
                              "Then": ['I see "Found"']}}
        self.cat = self.qa / "scenarios.json"
        self.catalog = {"schemaVersion": 1, "application": "DEMO", "basis": basis, "scenarios": [self.row]}
        qa.write(self.cat, self.catalog)

    def cli(self, *args, expected=0):
        with contextlib.redirect_stdout(StringIO()) as out, contextlib.redirect_stderr(StringIO()) as err:
            status = qa.main(["--project", str(self.project), "--app", "DEMO", *args])
        self.assertEqual(expected, status, err.getvalue())
        return out.getvalue().strip()

    def prepare(self):
        self.cli("init")
        self.cli("features")
        self.cli("sample", "--seed", "42")
        framework = self.project / "qa"
        shutil.copyfile(framework / "profiles/example.json", framework / "profiles/DEMO.json")
        self.environments("http://127.0.0.1:1")
        qa.write(self.qa / "verification/approval.json",
                 {"catalogHash": qa.digest(self.cat), "approvedBy": "QA reviewer",
                  "sampleHash": qa.digest(self.qa / "verification/sample.json"),
                  "independentReviewPassed": True, "manualSamplePassed": True})
        self.approve_automation()
        return framework

    def environments(self, origin):
        suite = self.cli("suite") if (self.qa / "verification/approval.json").exists() else None
        qa.write(self.project / "qa/environments/DEMO.json",
                 {system: {"alias": f"qa-{system}", "origin": origin} for system in ("appian", "java")})
        if suite:
            self.assertEqual(suite, self.cli("suite"))

    def review(self, round_, *statuses):
        findings = [{"id": f"AR-{i:03}", "severity": "high", "status": status,
                     "issue": "Then step does not assert the result",
                     **({"verification": "The Then step now checks the exact outcome."}
                        if status == "fixed" else {})}
                    for i, status in enumerate(statuses, 1)]
        qa.write(self.qa / "automation/review.json", {"suite": self.cli("suite"), "round": round_,
                                                      "reviewedBy": "reviewer", "findings": findings})

    def approve_automation(self):
        self.review(1, "fixed")
        qa.write(self.qa / "automation/approval.json",
                 {"suite": self.cli("suite"), "approvedBy": "QA reviewer", "reviewPassed": True,
                  "reviewHash": qa.digest(self.qa / "automation/review.json")})

    def automation_status(self, expected=0):
        return qa.json.loads(self.cli("automation", expected=expected) or "{}").get("status")

    def snapshot(self, review):
        return re.search(r"qa-review-snapshot: ([0-9a-f]{64})", review).group(1)

    def test_scenario_review_rejects_stale_human_decision(self):
        self.cli("init")
        self.cli("features")
        self.assertIn("prepare the manual sample", self.cli("status"))
        self.cli("sample", "--seed", "42")
        review = self.cli("review", "scenarios")
        self.assertIn('**Then:** I see "Found"', review)
        self.assertIn("Seeded high-confidence sample", review)
        report = self.qa / "verification/scenario-review.md"
        self.assertIn(report.as_uri(), review)
        content = report.read_text(encoding="utf-8")
        self.assertIn('**Then:** I see "Found"', content)
        self.assertNotIn("qa-review-snapshot", content)
        self.assertIn("review the scenario sample", self.cli("status"))
        self.cli("sample", "--seed", "43")
        self.cli("approve", "scenarios", "--by", "QA", "--snapshot", self.snapshot(review), expected=1)
        self.assertFalse((self.qa / "verification/approval.json").exists())
        review = self.cli("review", "scenarios")
        qa.write(report, "Edited scenario review\n")
        self.cli("approve", "scenarios", "--by", "QA", "--snapshot", self.snapshot(review), expected=1)
        review = self.cli("review", "scenarios")
        self.cli("approve", "scenarios", "--by", "QA", "--snapshot", self.snapshot(review))
        self.assertIn("prepare the shared automation", self.cli("status"))

    def test_automation_and_reference_review_record_current_evidence(self):
        self.prepare()
        (self.qa / "automation/approval.json").unlink()
        self.review(1, "open")
        self.cli("review", "automation", expected=1)
        self.review(2, "fixed")
        path = self.qa / "automation/review.json"
        data = qa.load(path)
        verification = data["findings"][0].pop("verification")
        qa.write(path, data)
        self.assertEqual(["AR-001"], qa.json.loads(self.cli("automation"))["missingVerification"])
        self.cli("review", "automation", expected=1)
        data["findings"][0]["verification"] = verification
        data["limitations"] = ["The synthetic server does not exercise authorization."]
        qa.write(path, data)
        review = self.cli("review", "automation")
        self.assertIn("AR-001 (high, fixed)", review)
        self.assertIn(f"Rechecked: {verification}", review)
        self.assertIn(data["limitations"][0], review)
        self.cli("approve", "automation", "--by", "QA", "--snapshot", self.snapshot(review))
        self.assertEqual("approved", self.automation_status())
        self.record("bad", "appian", "unexpected", ["failed"])
        self.cli("review", "reference", "--run", "bad", expected=1)
        good = self.record("good", "appian", "expected", ["passed"])
        review = self.cli("review", "reference", "--run", "good")
        self.assertIn("All 1 contract scenarios passed", review)
        self.cli("approve", "reference", "--run", "good", "--by", "QA", "--snapshot", self.snapshot(review))
        self.assertIn("Approved Appian references: good", self.cli("status"))
        self.assertEqual("QA", qa.load(good / "reference-approval.json")["approvedBy"])

    def test_automation_review_loop_gates_runs(self):
        framework = self.prepare()
        self.assertEqual("approved", self.automation_status())
        steps = self.qa / "steps/extra.ts"
        qa.write(steps, "export {};\n")
        self.assertEqual("review", self.automation_status())
        output = self.qa / "runs/A"
        qa.write(output / "playwright.json", self.play_result("expected", ["passed"]))
        run = ("results", "--run", "A", "--system", "appian", "--fixture", "f1",
               "--environment", "qa-appian", "--build", "b1", "--suite-hash")
        self.cli(*run, self.cli("suite"), expected=1)
        self.review(1, "open")
        self.assertEqual("rework", self.automation_status())
        qa.write(steps, "export const fixed = 1;\n")
        self.review(3, "open")
        self.assertEqual("escalate", self.automation_status(expected=1))
        self.review(2, "fixed", "accepted")
        self.assertEqual(None, self.automation_status(expected=1))
        self.review(2, "fixed")
        self.assertEqual("awaiting-approval", self.automation_status())
        self.cli(*run, self.cli("suite"), expected=1)
        self.approve_automation()
        self.cli(*run, self.cli("suite"))
        self.assertTrue((framework / "package.json").exists())

    def test_release_links_and_stale_review(self):
        self.prepare()
        self.cli("init")
        self.cli("suite")
        self.row["title"] = "Updated title"
        qa.write(self.cat, self.catalog)
        self.cli("features")
        self.cli("suite", expected=1)
        self.row["storyIds"] = ["DEMO-US-B-01.02"]
        qa.write(self.cat, self.catalog)
        self.cli("features", expected=1)
        qa.write(self.story_md, "### US-01.01 Revised behavior\n")
        self.cli("sample", "--seed", "12", expected=1)

    def test_manual_sample_and_investigation(self):
        investigation = deepcopy(self.row)
        investigation.update(id="SC-DEMO-0002", kind="investigate", confidence="low")
        self.catalog["scenarios"].append(investigation)
        qa.write(self.cat, self.catalog)
        self.prepare()
        self.cli("sample", "--seed", "42")
        sample_path = self.qa / "verification/sample.json"
        sampled = qa.load(sample_path)
        self.assertEqual(sampled["lowConfidence"], [investigation["id"]])
        self.assertEqual(sampled["highConfidenceSample"], [self.sid])
        self.assertNotIn(investigation["id"], (self.qa / "features/DEMO.feature").read_text())

    def play_result(self, status, attempts):
        return {"suites": [{"specs": [{"title": f"{self.sid} Confirm a lookup",
                 "tests": [{"expectedStatus": "passed", "status": status,
                            "results": [{"status": attempt} for attempt in attempts]}]}]}]}

    def record(self, name, system, status, attempts):
        output = self.qa / "runs" / name
        qa.write(output / "playwright.json", self.play_result(status, attempts))
        self.cli("results", "--run", name, "--system", system, "--fixture", "fixtures-v1",
                 "--environment", f"qa-{system}", "--build", "demo-v1", "--suite-hash", self.cli("suite"))
        return output

    def test_referral_stays_qa_owned_and_execution_coverage_is_separate(self):
        self.prepare()
        output = self.record("A", "appian", "flaky", ["failed", "passed"])
        qa.write(output / "analysis.json", {"cases": {self.sid: {
            "kind": "story-discrepancy", "reviewedBy": "QA", "expected": "Found",
            "observed": "No result", "evidence": "Redacted note",
        }}})
        ba_hash = qa.digest(self.app / "handoff.json")
        self.cli("report", "--run", "A")
        self.cli("handoff")
        self.assertEqual(ba_hash, qa.digest(self.app / "handoff.json"))
        self.assertFalse((self.app / "findings.json").exists())
        self.assertEqual(qa.load(output / "reconciliation-request.json")["cases"][0]["id"], self.sid)
        coverage = qa.load(self.qa / "reports/traceability.json")["rulePathCoverage"]
        self.assertEqual(coverage, {"designed": ["BR-001"], "passed": [],
                                    "denominator": ["BR-001", "BR-002"]})

    def test_comparison_requires_approved_reference_and_reviewed_mismatch(self):
        self.prepare()
        source = self.record("A", "appian", "expected", ["passed"])
        target = self.record("B", "java", "unexpected", ["failed"])
        self.cli("report", "--run", "B", "--reference", "A", expected=1)
        qa.write(source / "reference-approval.json",
                 {"approvedBy": "QA", "pendingDiscrepancies": False,
                  "resultHash": qa.digest(source / "run-result.json")})
        self.cli("report", "--run", "B", "--reference", "A")
        report = target / "execution-report.md"
        self.assertIn("Unresolved", report.read_text())
        qa.write(target / "analysis.json", {"cases": {self.sid: {
            "kind": "behavior-mismatch", "reviewedBy": "QA", "evidence": "Redacted note",
        }}})
        self.cli("report", "--run", "B", "--reference", "A")
        self.assertIn("Migration defect", report.read_text())
        self.assertIn("Migration defect: 1", (self.qa / "reports/completion-report.md").read_text())

    @unittest.skipUnless(os.environ.get("QA_TEST_NODE") == "1", "Node scaffold smoke is opt-in")
    def test_generated_runner_lists_both_systems(self):
        self.row["steps"]["Given"].append('the request in "Lookup result" shows "Pending"')
        self.row["steps"]["Then"] = ['I see "Found" for the request in "Lookup result"']
        qa.write(self.cat, self.catalog)
        framework = self.prepare()

        def npm(*args, env=None, expected=0):
            result = subprocess.run(["npm", *args], cwd=framework, env=env, text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=120)
            self.assertEqual(expected, result.returncode, result.stdout)
            return result.stdout

        npm("ci", "--no-audit", "--no-fund")
        npm("run", "typecheck")
        selected = dict(os.environ, QA_APP="DEMO", TARGET="appian")
        selected_steps = self.qa / "steps/check.ts"
        qa.write(selected_steps, 'export const incorrect: number = "not a number";\n')
        self.assertIn("steps/check.ts", npm("run", "typecheck", env=selected, expected=1))
        selected_steps.unlink()
        qa.write(self.project / "apps/OTHER/qa/steps/check.ts",
                 'export const incorrect: number = "not a number";\n')
        npm("run", "typecheck", env=selected)
        for system in ("appian", "java"):
            env = dict(os.environ, QA_APP="DEMO", TARGET=system)
            npm("run", "generate", env=env)
            self.assertIn(self.sid, npm("run", "list", env=env))
        focused = framework / ".features-gen/DEMO/focused.spec.ts"
        qa.write(focused, 'import { test } from "@playwright/test";\ntest.only("focused", () => {});\n')
        self.assertIn("forbidOnly", npm("run", "list", env=selected, expected=1))
        focused.unlink()
        if os.environ.get("QA_TEST_BROWSER") != "1":
            return
        browser_env = dict(os.environ)
        if os.environ.get("QA_TEST_INSTALL_BROWSER") == "1":
            browser_env["PLAYWRIGHT_BROWSERS_PATH"] = str(self.project / "browser")
            npm("exec", "--", "playwright", "install", "chromium", "--only-shell", env=browser_env)

        mode = "match"

        class SyntheticLookup(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                label, region = (("Find", "Source result") if self.path == "/source"
                                 else ("Search", "Target result"))
                reference = "REQ-2" if mode == "wrong-request" else "REQ-1"
                initial = "Ready" if mode == "wrong-initial-state" else "Pending"
                outcome = "Not found" if mode == "wrong-outcome" else "Found"
                self.wfile.write(
                    f"""<p>Found</p><section aria-label="{region}"><p id="reference">REQ-1</p>
                    <button onclick="document.getElementById('result').textContent='{outcome}';
                    document.getElementById('reference').textContent='{reference}'">
                    {label}</button><p id="result">{initial}</p></section>""".encode()
                )

            def log_message(self, *_):
                pass

        with ThreadingHTTPServer(("127.0.0.1", 0), SyntheticLookup) as server:
            worker = Thread(target=server.serve_forever)
            worker.start()
            try:
                origin = f"http://127.0.0.1:{server.server_port}"
                qa.write(framework / "profiles/DEMO.json", {
                    "systems": {
                        "appian": {"pages": {"Lookup": "/source"},
                                   "labels": {"Lookup result": "Source result"}},
                        "java": {"pages": {"Lookup": "/target"},
                                 "labels": {"Find": "Search", "Lookup result": "Target result"}},
                    },
                    "roles": {"Clerk": {}}, "fixtures": {"sample": {"requestReference": "REQ-1"}},
                })
                self.approve_automation()
                self.environments(origin)
                for system in ("appian", "java"):
                    env = dict(browser_env, QA_APP="DEMO", TARGET=system, QA_RUN=system,
                               QA_BASE_URL=origin, QA_RUN_APPROVED="yes")
                    suite = self.cli("suite")
                    npm("test", env=env)
                    self.cli("results", "--run", system, "--system", system, "--fixture", "sample-v1",
                             "--environment", f"qa-{system}", "--build", "demo-v1", "--suite-hash", suite)
                    self.assertEqual("PASS", qa.load(
                        self.qa / f"runs/{system}/run-result.json")["results"][self.sid])
                for mode in ("wrong-initial-state", "wrong-request", "wrong-outcome"):
                    npm("test", expected=1, env=dict(
                        browser_env, QA_APP="DEMO", TARGET="java", QA_RUN=mode,
                        QA_BASE_URL=origin, QA_RUN_APPROVED="yes"))
                    report = qa.load(self.qa / f"runs/{mode}/playwright.json")
                    self.assertEqual("FAIL", qa.runner_results(report, [self.row])[self.sid])
            finally:
                server.shutdown()
                worker.join()


if __name__ == "__main__":
    unittest.main()
