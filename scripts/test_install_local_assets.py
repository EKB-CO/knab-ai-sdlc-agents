"""Offline installer checks; Python is needed only to run these tests."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent


def bash_path(path):
    value = str(path).replace("\\", "/")
    if len(value) > 1 and value[1] == ":":
        return "/" + value[0].lower() + value[2:]
    return value


def script_runtimes():
    """Installed script runtimes. KNAB_TEST_RUNTIMES=powershell limits them, for Windows runners where bash may be WSL."""
    wanted = os.environ.get("KNAB_TEST_RUNTIMES", "powershell,bash").split(",")
    return [(name, shutil.which(name)) for name in ("powershell", "bash") if name in wanted and shutil.which(name)]


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="knab-install-test-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name).resolve()
        self.runtimes = script_runtimes()
        self.assertTrue(self.runtimes, "Install PowerShell or Bash to run installer checks.")

    def fixture(self, runtime):
        library = self.base / runtime / "library with spaces"
        (library / "scripts").mkdir(parents=True)
        for name in ("install-local-assets.ps1", "install-local-assets.sh"):
            shutil.copy2(ROOT / "scripts" / name, library / "scripts" / name)
        agents = library / ".github" / "agents"
        agents.mkdir(parents=True)
        (agents / "fixture.agent.md").write_text("fixture agent\n", encoding="utf-8")
        skill = library / ".github" / "skills" / "fixture"
        (skill / "references").mkdir(parents=True)
        (skill / "templates" / "empty").mkdir(parents=True)
        (skill / "SKILL.md").write_text("fixture skill\n", encoding="utf-8")
        (skill / "references" / "guide.md").write_text("nested guide\n", encoding="utf-8")
        shutil.copytree(
            ROOT / "java" / "skills" / "java-best-practices",
            library / ".github" / "skills" / "java-best-practices",
        )
        project = library.parent / "project with spaces"
        project.mkdir()
        home = library.parent / "isolated home"
        home.mkdir()
        return library, project, home

    def run_install(self, runtime, executable, library, project, home, scope, dry=False):
        env = os.environ.copy()
        if runtime == "powershell":
            env.update(KNAB_TEST_HOME=str(home), KNAB_TEST_PROJECT=str(project),
                       KNAB_TEST_SCRIPT=str(library / "scripts" / "install-local-assets.ps1"))
            invocation = "& $env:KNAB_TEST_SCRIPT -Scope " + scope
            if scope == "Repository":
                invocation += " -RepositoryPath $env:KNAB_TEST_PROJECT"
            if dry:
                invocation += " -DryRun"
            command = [executable, "-NoProfile", "-NonInteractive", "-Command",
                       "$ErrorActionPreference='Stop'; "
                       "Set-Variable -Name HOME -Value $env:KNAB_TEST_HOME -Force; " + invocation]
        else:
            env["HOME"] = bash_path(home)
            command = [executable, bash_path(library / "scripts" / "install-local-assets.sh"),
                       scope.lower()]
            if scope == "Repository":
                command.append(bash_path(project))
            if dry:
                command.append("--dry-run")
        return subprocess.run(command, env=env, capture_output=True, text=True, timeout=300)

    def test_dry_run_writes_nothing_in_both_scopes(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project, home = self.fixture(runtime)
                for scope in ("User", "Repository"):
                    result = self.run_install(runtime, executable, library, project, home, scope, True)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("Would ", result.stdout)
                self.assertFalse((home / ".copilot").exists())
                self.assertFalse((project / ".github").exists())

    def test_complete_copy_idempotency_and_unrelated_files(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project, home = self.fixture(runtime)
                for scope, target in (("User", home / ".copilot"), ("Repository", project / ".github")):
                    target.mkdir()
                    baseline = target / "copilot-instructions.md"
                    baseline.write_text("keep project rules\n", encoding="utf-8")
                    project_skill = target / "skills" / "project-only" / "SKILL.md"
                    project_skill.parent.mkdir(parents=True)
                    project_skill.write_text("keep project skill\n", encoding="utf-8")
                    for _ in range(2):
                        result = self.run_install(runtime, executable, library, project, home, scope)
                        self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("Unchanged:", result.stdout)
                    self.assertTrue((target / "skills" / "fixture" / "templates" / "empty").is_dir())
                    for source in (library / ".github").rglob("*"):
                        if source.is_file():
                            installed = target / source.relative_to(library / ".github")
                            self.assertEqual(installed.read_bytes(), source.read_bytes())
                    self.assertEqual(baseline.read_text(), "keep project rules\n")
                    self.assertEqual(project_skill.read_text(), "keep project skill\n")
                    self.assertFalse((target / "instructions").exists())

    def add_java_root(self, library):
        java = library / "java"
        (java / "agents").mkdir(parents=True)
        (java / "agents" / "java-dev.agent.md").write_text("java agent\n", encoding="utf-8")
        (java / "skills" / "java-extra" / "references").mkdir(parents=True)
        (java / "skills" / "java-extra" / "SKILL.md").write_text("java skill\n", encoding="utf-8")
        (java / "skills" / "java-extra" / "references" / "r.md").write_text("java ref\n", encoding="utf-8")
        (java / "README.md").write_text("team notes\n", encoding="utf-8")
        return java

    def test_java_root_is_installed_together_with_github_and_updated(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project, home = self.fixture(runtime)
                java = self.add_java_root(library)
                for scope, target in (("User", home / ".copilot"), ("Repository", project / ".github")):
                    result = self.run_install(runtime, executable, library, project, home, scope)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn("2 agent(s), 3 skill(s)", result.stdout)
                    self.assertEqual((target / "agents" / "java-dev.agent.md").read_text(), "java agent\n")
                    self.assertEqual((target / "agents" / "fixture.agent.md").read_text(), "fixture agent\n")
                    self.assertEqual((target / "skills" / "java-extra" / "references" / "r.md").read_text(), "java ref\n")
                    self.assertTrue((target / "skills" / "fixture" / "SKILL.md").is_file())
                    self.assertFalse((target / "README.md").exists())
                    self.assertFalse((target / "java").exists())
                (java / "skills" / "java-extra" / "SKILL.md").write_text("new java skill\n", encoding="utf-8")
                result = self.run_install(runtime, executable, library, project, home, "Repository")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Update:", result.stdout)
                self.assertEqual((project / ".github" / "skills" / "java-extra" / "SKILL.md").read_text(), "new java skill\n")

    def test_asset_in_both_roots_is_refused(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project, home = self.fixture(runtime)
                java = self.add_java_root(library)
                shutil.copytree(library / ".github" / "skills" / "fixture", java / "skills" / "fixture")
                result = self.run_install(runtime, executable, library, project, home, "Repository")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("exists in both", result.stderr)
                self.assertFalse((project / ".github").exists())

    def test_library_itself_is_refused_as_target(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, _, home = self.fixture(runtime)
                self.add_java_root(library)
                result = self.run_install(runtime, executable, library, library, home, "Repository")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("cannot be the target", result.stderr)
                self.assertFalse((library / ".github" / "agents" / "java-dev.agent.md").exists())

    def test_conflict_preflight_preserves_all_existing_content(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project, home = self.fixture(runtime)
                target = project / ".github" / "skills" / "fixture"
                target.mkdir(parents=True)
                existing = target / "SKILL.md"
                existing.write_text("personal changes\n", encoding="utf-8")
                result = self.run_install(runtime, executable, library, project, home, "Repository")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Conflict:", result.stderr)
                self.assertEqual(existing.read_text(), "personal changes\n")
                self.assertFalse((project / ".github" / "agents").exists())
                self.assertFalse((target.parent / "java-best-practices").exists())

    def test_actual_catalog_preview(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                _, project, home = self.fixture(runtime)
                result = self.run_install(runtime, executable, ROOT, project, home, "Repository", True)
                self.assertEqual(result.returncode, 0, result.stderr)
                agent_count = sum(len(list((ROOT / r / "agents").glob("*.agent.md"))) for r in (".github", "java"))
                skill_count = sum(len(list((ROOT / r / "skills").glob("*/SKILL.md"))) for r in (".github", "java"))
                self.assertIn(f"{agent_count} agent(s), {skill_count} skill(s)", result.stdout)
                self.assertFalse((project / ".github").exists())

    def test_missing_skill_and_parent_file_fail_before_copying(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project, home = self.fixture(runtime)
                skill_file = library / ".github" / "skills" / "fixture" / "SKILL.md"
                skill_file.unlink()
                result = self.run_install(runtime, executable, library, project, home, "Repository")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Missing SKILL.md", result.stderr)
                self.assertFalse((project / ".github").exists())
                skill_file.write_text("fixture skill\n", encoding="utf-8")
                (project / ".github").mkdir()
                (project / ".github" / "skills").write_text("not a directory\n", encoding="utf-8")
                result = self.run_install(runtime, executable, library, project, home, "Repository")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Parent path is not a directory", result.stderr)
                self.assertFalse((project / ".github" / "agents").exists())

    def test_managed_updates_remove_obsolete_bundle_files_and_protect_edits(self):
        for runtime, executable in self.runtimes:
            for scope in ("User", "Repository"):
                with self.subTest(runtime=runtime, scope=scope):
                    library, project, home = self.fixture(runtime + "-" + scope)
                    result = self.run_install(runtime, executable, library, project, home, scope)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    source = library / ".github" / "skills" / "fixture"
                    (source / "references" / "guide.md").unlink()
                    (source / "references" / "new.md").write_text("latest source\n", encoding="utf-8")
                    preview = self.run_install(runtime, executable, library, project, home, scope, True)
                    self.assertEqual(preview.returncode, 0, preview.stderr)
                    self.assertIn("update", preview.stdout.lower())
                    target = home / ".copilot" if scope == "User" else project / ".github"
                    installed = target / "skills" / "fixture"
                    self.assertTrue((installed / "references" / "guide.md").exists())
                    result = self.run_install(runtime, executable, library, project, home, scope)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertFalse((installed / "references" / "guide.md").exists())
                    self.assertEqual((installed / "references" / "new.md").read_text(), "latest source\n")
                    (installed / "SKILL.md").write_text("local edit\n", encoding="utf-8")
                    (source / "SKILL.md").write_text("new upstream version\n", encoding="utf-8")
                    result = self.run_install(runtime, executable, library, project, home, scope)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("Conflict:", result.stderr)
                    self.assertEqual((installed / "SKILL.md").read_text(), "local edit\n")

    def test_ownership_records_work_across_script_runtimes(self):
        if len(self.runtimes) < 2:
            self.skipTest("Both script runtimes are needed for cross-runtime ownership checks.")
        first, second = self.runtimes[:2]
        library, project, home = self.fixture(first[0])
        result = self.run_install(*first, library, project, home, "Repository")
        self.assertEqual(result.returncode, 0, result.stderr)
        (library / ".github" / "skills" / "fixture" / "SKILL.md").write_text("new version\n", encoding="utf-8")
        result = self.run_install(*second, library, project, home, "Repository")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Update:", result.stdout)
        self.assertEqual((project / ".github" / "skills" / "fixture" / "SKILL.md").read_text(), "new version\n")


class HeadlessTests(unittest.TestCase):
    """Headless mode: whole catalog minus the exclusion manifest into a CI work tree."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="knab-headless-test-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name).resolve()
        self.runtimes = script_runtimes()
        self.assertTrue(self.runtimes)
        if not shutil.which("git"):
            self.skipTest("git is required for headless checks")

    def git(self, project, *args):
        return subprocess.run(["git", "-C", str(project), "-c", "user.email=t@example.invalid",
                               "-c", "user.name=t", *args], capture_output=True, text=True, check=True).stdout

    def fixture(self, name):
        root = self.base / name
        library = root / "lib"
        (library / "scripts").mkdir(parents=True)
        for script in ("install-local-assets.ps1", "install-local-assets.sh"):
            shutil.copy2(ROOT / "scripts" / script, library / "scripts" / script)
        github = library / ".github"
        (github / "agents").mkdir(parents=True)
        for agent in ("dev", "reviewer", "local-only"):
            (github / "agents" / f"{agent}.agent.md").write_text(f"{agent}\n", encoding="utf-8")
        for skill in ("shared", "secret", "optional"):
            (github / "skills" / skill / "references").mkdir(parents=True)
            (github / "skills" / skill / "SKILL.md").write_text(f"{skill}\n", encoding="utf-8")
            (github / "skills" / skill / "references" / "r.md").write_text("ref\n", encoding="utf-8")
        (github / "instructions" / "java").mkdir(parents=True)
        (github / "instructions" / "java" / "rules.md").write_text("rules\n", encoding="utf-8")
        (github / "instructions" / "common.instructions.md").write_text("common\n", encoding="utf-8")
        (github / "instructions" / "README.md").write_text("library notes\n", encoding="utf-8")
        (github / "headless-excluded.txt").write_text(
            "# comment\nlocal-only\nsecret\ninstructions/README.md\n", encoding="utf-8")
        project = root / "project"
        project.mkdir()
        subprocess.run(["git", "init", "-q", str(project)], check=True)
        (project / "README.md").write_text("project\n", encoding="utf-8")
        self.git(project, "add", ".")
        self.git(project, "commit", "-qm", "init")
        return library, project

    def run_headless(self, runtime, executable, library, project, excludes=(), dry=False):
        env = os.environ.copy()
        if runtime == "powershell":
            env.update(KNAB_TEST_PROJECT=str(project),
                       KNAB_TEST_SCRIPT=str(library / "scripts" / "install-local-assets.ps1"))
            invocation = "& $env:KNAB_TEST_SCRIPT -Scope Headless -RepositoryPath $env:KNAB_TEST_PROJECT"
            if excludes:
                invocation += " -Exclude " + ",".join("'%s'" % e for e in excludes)
            if dry:
                invocation += " -DryRun"
            command = [executable, "-NoProfile", "-NonInteractive", "-Command",
                       "$ErrorActionPreference='Stop'; " + invocation]
        else:
            command = [executable, bash_path(library / "scripts" / "install-local-assets.sh"),
                       "headless", bash_path(project)]
            for item in excludes:
                command += ["--exclude", item]
            if dry:
                command.append("--dry-run")
        return subprocess.run(command, env=env, capture_output=True, text=True, timeout=300)

    def test_copies_catalog_minus_exclusions_and_stays_out_of_git(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project = self.fixture("copy-" + runtime)
                result = self.run_headless(runtime, executable, library, project, ["optional"])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                github = project / ".github"
                for present in ("agents/dev.agent.md", "agents/reviewer.agent.md", "skills/shared/SKILL.md",
                                "skills/shared/references/r.md", "instructions/java/rules.md",
                                "instructions/common.instructions.md", ".knab-headless-manifest"):
                    self.assertTrue((github / present).is_file(), present)
                for absent in ("agents/local-only.agent.md", "skills/secret", "skills/optional",
                               "instructions/README.md"):
                    self.assertFalse((github / absent).exists(), absent)
                self.assertEqual(self.git(project, "status", "--porcelain", "--untracked-files=all"), "")
                manifest = (github / ".knab-headless-manifest").read_text()
                self.assertIn("skills/shared\n", manifest)
                self.assertIn("revision=", manifest)
                again = self.run_headless(runtime, executable, library, project, ["optional"])
                self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
                exclude = (project / ".git" / "info" / "exclude").read_text()
                self.assertEqual(exclude.count("# knab-headless begin"), 1)

    def test_java_root_is_copied_excluded_and_checked_for_duplicates(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project = self.fixture("java-" + runtime)
                java = library / "java"
                (java / "agents").mkdir(parents=True)
                (java / "agents" / "java-dev.agent.md").write_text("java\n", encoding="utf-8")
                for skill in ("java-a", "java-b"):
                    (java / "skills" / skill).mkdir(parents=True)
                    (java / "skills" / skill / "SKILL.md").write_text(f"{skill}\n", encoding="utf-8")
                (java / "instructions" / "java").mkdir(parents=True)
                (java / "instructions" / "java" / "style.md").write_text("style\n", encoding="utf-8")
                result = self.run_headless(runtime, executable, library, project, ["java-b"])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                github = project / ".github"
                for present in ("agents/dev.agent.md", "agents/java-dev.agent.md", "skills/java-a/SKILL.md",
                                "instructions/java/rules.md", "instructions/java/style.md"):
                    self.assertTrue((github / present).is_file(), present)
                self.assertFalse((github / "skills" / "java-b").exists())
                self.assertEqual(self.git(project, "status", "--porcelain", "--untracked-files=all"), "")
                (java / "instructions" / "java" / "rules.md").write_text("second copy\n", encoding="utf-8")
                result = self.run_headless(runtime, executable, library, project)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("exists in both", result.stderr)

    def test_tracked_project_assets_win_and_are_reported(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project = self.fixture("collision-" + runtime)
                own = project / ".github" / "skills" / "shared"
                own.mkdir(parents=True)
                (own / "SKILL.md").write_text("repo skill\n", encoding="utf-8")
                tracked_rule = project / ".github" / "instructions" / "java" / "rules.md"
                tracked_rule.parent.mkdir(parents=True)
                tracked_rule.write_text("repo rules\n", encoding="utf-8")
                self.git(project, "add", ".")
                self.git(project, "commit", "-qm", "repo assets")
                result = self.run_headless(runtime, executable, library, project)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("project-owned", result.stdout)
                self.assertIn("skills/shared", result.stdout)
                self.assertEqual((own / "SKILL.md").read_text(), "repo skill\n")
                self.assertFalse((own / "references").exists())
                self.assertEqual(tracked_rule.read_text(), "repo rules\n")
                self.assertTrue((project / ".github" / "skills" / "optional" / "SKILL.md").is_file())
                self.assertNotIn("/.github/skills/shared", (project / ".git" / "info" / "exclude").read_text())
                self.assertEqual(self.git(project, "status", "--porcelain", "--untracked-files=all"), "")

    def test_untracked_foreign_file_is_not_overwritten(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project = self.fixture("foreign-" + runtime)
                foreign = project / ".github" / "agents" / "dev.agent.md"
                foreign.parent.mkdir(parents=True)
                foreign.write_text("someone's draft\n", encoding="utf-8")
                result = self.run_headless(runtime, executable, library, project)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("untracked project file", result.stdout)
                self.assertEqual(foreign.read_text(), "someone's draft\n")

    def test_stale_copies_are_removed_but_unrelated_files_stay(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project = self.fixture("stale-" + runtime)
                result = self.run_headless(runtime, executable, library, project)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                github = project / ".github"
                self.assertTrue((github / "skills" / "optional" / "SKILL.md").is_file())
                self.assertTrue((github / "instructions" / "java" / "rules.md").is_file())
                keep = github / "skills" / "mine" / "SKILL.md"
                keep.parent.mkdir(parents=True)
                keep.write_text("project skill\n", encoding="utf-8")
                shutil.rmtree(library / ".github" / "instructions" / "java")
                result = self.run_headless(runtime, executable, library, project, ["optional"])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("Removed stale", result.stdout)
                self.assertFalse((github / "skills" / "optional").exists())
                self.assertFalse((github / "instructions" / "java").exists())
                self.assertTrue((github / "skills" / "shared" / "SKILL.md").is_file())
                self.assertEqual(keep.read_text(), "project skill\n")
                exclude = (project / ".git" / "info" / "exclude").read_text()
                self.assertNotIn("skills/optional", exclude)
                self.assertNotIn("instructions/java", exclude)

    def test_dry_run_writes_nothing(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project = self.fixture("dry-" + runtime)
                before = (project / ".git" / "info" / "exclude").read_text()
                result = self.run_headless(runtime, executable, library, project, dry=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("Would Copy", result.stdout)
                self.assertFalse((project / ".github").exists())
                self.assertEqual((project / ".git" / "info" / "exclude").read_text(), before)

    def test_unknown_exclusion_warns_and_bad_project_fails(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project = self.fixture("warn-" + runtime)
                result = self.run_headless(runtime, executable, library, project, ["no-such-asset"])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("matches nothing", result.stdout)
                plain = self.base / ("plain-" + runtime)
                plain.mkdir()
                result = self.run_headless(runtime, executable, library, plain)
                self.assertNotEqual(result.returncode, 0)
                self.assertFalse((plain / ".github").exists())

    def test_real_catalog_ships_workers_and_not_factory_assets(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                _, project = self.fixture("real-" + runtime)
                result = self.run_headless(runtime, executable, ROOT, project)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                github = project / ".github"
                for present in ("agents/java-developer.agent.md", "agents/java-reviewer.agent.md",
                                "skills/java-best-practices/SKILL.md", "skills/net-to-java-migration/SKILL.md",
                                "instructions/java/review_verdict.md",
                                "instructions/common/scope_and_git_hygiene.md"):
                    self.assertTrue((github / present).is_file(), present)
                self.assertFalse((github / "agents" / "ai-sdlc-factory-agent.agent.md").exists())
                for skill in ("dmtools-dart", "dmtools-java", "dmtools-factory-architecture",
                              "dmtools-agent-authoring", "ai-sdlc-security-governance",
                              "ai-context-engineering", "agent-repo-scaffolding",
                              "agentic-orchestration-patterns", "github-actions-sdlc-pipeline",
                              "factory-ops-troubleshooting", "sdlc-tracker-integrations",
                              "token-burn-monitoring", "token-spend-tracking"):
                    self.assertFalse((github / "skills" / skill).exists(), skill)
                self.assertEqual(self.git(project, "status", "--porcelain", "--untracked-files=all"), "")
                result = self.run_headless(runtime, executable, ROOT, project, ["net-to-java-migration"])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertFalse((github / "skills" / "net-to-java-migration").exists())


if __name__ == "__main__":
    unittest.main()
