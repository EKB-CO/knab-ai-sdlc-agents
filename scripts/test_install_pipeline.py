"""Offline tests for scripts/install_pipeline.py (stdlib only). Run: python scripts/test_install_pipeline.py"""
import json, re, subprocess, sys, tempfile, unittest
from pathlib import Path

LIB = Path(__file__).resolve().parent.parent
SCRIPT = LIB / "scripts" / "install_pipeline.py"
VALUES = {"jira_project": "ABC", "upstream_ref": "0123456789abcdef0123456789abcdef01234567"}


def run(project, values, *extra):
    vf = Path(project) / "values.json"
    vf.write_text(json.dumps(values))
    return subprocess.run([sys.executable, str(SCRIPT), str(project), "--values", str(vf), *extra],
                          capture_output=True, text=True)


class InstallPipeline(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_dry_run_writes_nothing(self):
        r = run(self.p, VALUES, "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse((self.p / ".github").exists())
        self.assertFalse((self.p / ".knab-pipeline-manifest.json").exists())

    def test_vendored_install_renders_without_placeholders_and_is_idempotent(self):
        r = run(self.p, VALUES)
        self.assertEqual(r.returncode, 0, r.stderr + r.stdout)
        for f in ("jira-teammate.yml", "jira-sm.yml", "jira-rework-signal.yml", "knab-jira-teammate.yml"):
            self.assertTrue((self.p / ".github/workflows" / f).is_file(), f)
        self.assertIn("uses: ./.github/workflows/knab-jira-teammate.yml", (self.p / ".github/workflows/jira-teammate.yml").read_text())
        sm = (self.p / ".dmtools/runners/generic/jira-sm.json").read_text()
        self.assertIn("project = ABC", sm)
        json.loads(sm)
        for path in self.p.rglob("*"):
            if path.is_file() and path.suffix in {".yml", ".json", ".js", ".md"} and ".knab-agents" not in path.parts and path.name != "values.json":
                self.assertIsNone(re.search(r"\{\{[A-Z_]+\}\}", path.read_text("utf-8")), path)
        r2 = run(self.p, VALUES)
        self.assertEqual(r2.returncode, 0)
        self.assertIn("0 created, 0 updated", r2.stdout)

    def test_vendored_library_excludes_factory_only_assets_and_workflows(self):
        run(self.p, VALUES)
        lib = self.p / ".knab-agents"
        self.assertTrue((lib / "scripts/pipeline/install-dmtools.sh").is_file())
        self.assertFalse((lib / ".github/agents/ai-sdlc-factory-agent.agent.md").exists())
        self.assertFalse((lib / ".github/skills/client-repo-onboarding").exists())
        self.assertFalse((lib / ".github/workflows").exists())
        # The Java team's java/ folder is vendored into the same .github/ copy.
        for f in ("agents/java-developer.agent.md", "skills/java-best-practices/SKILL.md",
                  "skills/java-spring-conversion/SKILL.md", "instructions/java/review_verdict.md"):
            self.assertTrue((lib / ".github" / f).is_file(), f)
        self.assertFalse((lib / "java").exists())

    def test_seed_files_are_never_overwritten_and_managed_conflicts_are_reported(self):
        run(self.p, VALUES)
        (self.p / ".dmtools/config.js").write_text("// mine\n")
        (self.p / ".dmtools/runners/generic/recover-merged-pr.json").write_text("{}\n")
        r = run(self.p, VALUES)
        self.assertEqual(r.returncode, 2)
        self.assertIn("CONFLICT  .dmtools/runners/generic/recover-merged-pr.json", r.stdout)
        self.assertEqual((self.p / ".dmtools/config.js").read_text(), "// mine\n")

    def test_unmodified_managed_file_is_updated(self):
        run(self.p, VALUES)
        f = self.p / ".dmtools/runners/generic/jira-sm.json"
        r = run(self.p, {**VALUES, "jira_project": "XYZ"})
        self.assertEqual(r.returncode, 0, r.stdout)
        self.assertIn("project = XYZ", f.read_text())

    def test_referenced_mode_needs_pins_and_skips_vendoring(self):
        r = run(self.p, VALUES, "--mode", "referenced")
        self.assertNotEqual(r.returncode, 0)
        r = run(self.p, {**VALUES, "library_repository": "org/knab-ai-sdlc-agents", "library_ref": "a" * 40}, "--mode", "referenced")
        self.assertEqual(r.returncode, 0, r.stderr)
        stub = (self.p / ".github/workflows/jira-teammate.yml").read_text()
        self.assertIn("uses: org/knab-ai-sdlc-agents/.github/workflows/knab-jira-teammate.yml@" + "a" * 40, stub)
        self.assertFalse((self.p / ".knab-agents").exists())
        self.assertFalse((self.p / ".github/workflows/knab-jira-teammate.yml").exists())

    def test_angular_stack(self):
        r = run(self.p, VALUES, "--stack", "angular")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("project = ABC", (self.p / ".dmtools/runners/generic/jira-sm.json").read_text())
        self.assertIn(".dmtools/runners/angular/copilot-story-dev.json", (self.p / ".dmtools/runners/generic/jira-sm.json").read_text())
        self.assertIn("npm,npx,node,ng", (self.p / ".dmtools/runners/angular/copilot-story-dev.json").read_text())

    def test_unknown_stack_fails(self):
        self.assertNotEqual(run(self.p, VALUES, "--stack", "cobol").returncode, 0)

    def test_existing_ci_gate_is_not_touched(self):
        f = self.p / ".github/instructions/ci-gate.instructions.md"
        f.parent.mkdir(parents=True)
        f.write_text("mine\n")
        run(self.p, VALUES)
        self.assertEqual(f.read_text(), "mine\n")


if __name__ == "__main__":
    unittest.main()
