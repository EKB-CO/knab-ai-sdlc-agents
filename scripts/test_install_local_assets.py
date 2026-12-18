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


def find_powershell():
    """Windows PowerShell is `powershell`; PowerShell 7 on Linux/macOS (and optionally Windows) is `pwsh`."""
    return shutil.which("powershell") or shutil.which("pwsh")


def find_bash():
    """A bash that actually runs. On Windows `bash` on PATH is often the WSL launcher with no distro
    installed, so probe candidates and fall back to Git Bash."""
    candidates = [shutil.which("bash")]
    for root in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), os.environ.get("LOCALAPPDATA")):
        if root:
            candidates.append(str(Path(root) / "Git" / "bin" / "bash.exe"))
    for candidate in candidates:
        if not candidate or not Path(candidate).exists():
            continue
        try:
            probe = subprocess.run([candidate, "-c", "exit 0"], capture_output=True, timeout=30)
        except (OSError, subprocess.SubprocessError):
            continue
        if probe.returncode == 0:
            return candidate
    return None


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="knab-install-test-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name).resolve()
        self.runtimes = []
        if find_powershell():
            self.runtimes.append(("powershell", find_powershell()))
        if find_bash():
            self.runtimes.append(("bash", find_bash()))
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
            ROOT / ".github" / "skills" / "java-best-practices",
            library / ".github" / "skills" / "java-best-practices",
        )
        project = library.parent / "project with spaces"
        project.mkdir()
        home = library.parent / "isolated home"
        home.mkdir()
        return library, project, home

    def run_install(self, runtime, executable, library, project, home, scope, dry=False, profiles=()):
        env = os.environ.copy()
        if runtime == "powershell":
            env.update(KNAB_TEST_HOME=str(home), KNAB_TEST_PROJECT=str(project),
                       KNAB_TEST_SCRIPT=str(library / "scripts" / "install-local-assets.ps1"))
            invocation = "& $env:KNAB_TEST_SCRIPT -Scope " + scope
            if scope == "Repository":
                invocation += " -RepositoryPath $env:KNAB_TEST_PROJECT"
            if profiles:
                invocation += " -Profile " + ",".join(profiles)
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
            for profile in profiles:
                command += ["--profile", profile]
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
                agent_count = len(list((ROOT / ".github" / "agents").glob("*.agent.md")))
                skill_count = len(list((ROOT / ".github" / "skills").glob("*/SKILL.md")))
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

    # ---- role profiles ---------------------------------------------------------------

    def profile_fixture(self, name):
        library, project, home = self.fixture(name)
        github = library / ".github"
        for agent in ("dev-agent", "qa-agent"):
            (github / "agents" / f"{agent}.agent.md").write_text(f"{agent}\n", encoding="utf-8")
        for skill in ("common-skill", "java-skill", "qa-skill"):
            (github / "skills" / skill).mkdir(parents=True)
            (github / "skills" / skill / "SKILL.md").write_text(f"{skill}\n", encoding="utf-8")
        (github / "instructions" / "java").mkdir(parents=True)
        (github / "instructions" / "java" / "rules.md").write_text("rules\n", encoding="utf-8")
        for name_ in ("common", "testing", "unrelated"):
            (github / "instructions" / f"{name_}.instructions.md").write_text(f"{name_}\n", encoding="utf-8")
        profiles = github / "profiles"
        profiles.mkdir()
        (profiles / "core.profile").write_text(
            "description: Shared\nskill: common-skill\ninstruction: common.instructions.md\n", encoding="utf-8")
        (profiles / "dev.profile").write_text(
            "# developers\ndescription: Developers\nagent: dev-agent\nskill: java-skill\ninstruction: java/\n",
            encoding="utf-8")
        (profiles / "qa.profile").write_text(
            "description: Testers\nagent: qa-agent\nskill: qa-skill  # dependency\n"
            "instruction: testing.instructions.md\n", encoding="utf-8")
        return library, project, home

    @staticmethod
    def installed(target):
        found = set()
        for group in ("agents", "skills", "instructions"):
            root = target / group
            if not root.is_dir():
                continue
            if group == "instructions":
                found |= {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
            else:
                found |= {p.name for p in root.iterdir()}
        return found

    def test_profile_installs_only_selection_plus_core(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project, home = self.profile_fixture("select-" + runtime)
                result = self.run_install(runtime, executable, library, project, home, "Repository", profiles=["dev"])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                github = project / ".github"
                self.assertEqual(self.installed(github), {
                    "dev-agent.agent.md", "common-skill", "java-skill",
                    "common.instructions.md", "java/rules.md"})
                self.assertIn("Profile: dev", result.stdout)
                self.assertEqual((github / ".knab-agents-state" / "profile").read_text().split(), ["dev"])
                again = self.run_install(runtime, executable, library, project, home, "Repository", profiles=["dev"])
                self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
                self.assertNotIn("Install:", again.stdout)
                self.assertIn("Unchanged:", again.stdout)
                both = self.run_install(runtime, executable, library, project, home, "Repository", profiles=["dev", "qa"])
                self.assertEqual(both.returncode, 0, both.stdout + both.stderr)
                self.assertEqual(self.installed(github), {
                    "dev-agent.agent.md", "qa-agent.agent.md", "common-skill", "java-skill", "qa-skill",
                    "common.instructions.md", "java/rules.md", "testing.instructions.md"})
                self.assertEqual((github / ".knab-agents-state" / "profile").read_text().split(), ["dev", "qa"])

    def test_profile_at_user_scope_skips_instructions(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project, home = self.profile_fixture("user-" + runtime)
                result = self.run_install(runtime, executable, library, project, home, "User", profiles=["qa"])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(self.installed(home / ".copilot"), {"qa-agent.agent.md", "common-skill", "qa-skill"})
                self.assertIn("not installed at user scope", result.stdout)
                self.assertFalse((home / ".copilot" / "instructions").exists())

    def test_switching_profile_removes_unmodified_and_keeps_edited_bundles(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project, home = self.profile_fixture("switch-" + runtime)
                github = project / ".github"
                project_skill = github / "skills" / "project-only" / "SKILL.md"
                project_skill.parent.mkdir(parents=True)
                project_skill.write_text("keep\n", encoding="utf-8")
                for profiles in (["dev"], ["qa"]):
                    result = self.run_install(runtime, executable, library, project, home, "Repository", profiles=profiles)
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("Removed", result.stdout)
                self.assertEqual(self.installed(github), {
                    "qa-agent.agent.md", "common-skill", "qa-skill", "project-only",
                    "common.instructions.md", "testing.instructions.md"})
                self.assertFalse((github / "instructions" / "java").exists())
                self.assertFalse((github / ".knab-agents-state" / "agents" / "dev-agent.agent.md.sha256").exists())
                self.assertEqual(project_skill.read_text(), "keep\n")
                # an edited copy is kept, and a preview changes nothing
                (github / "skills" / "qa-skill" / "SKILL.md").write_text("my edit\n", encoding="utf-8")
                preview = self.run_install(runtime, executable, library, project, home, "Repository", True, ["dev"])
                self.assertEqual(preview.returncode, 0, preview.stdout + preview.stderr)
                self.assertIn("Would remove", preview.stdout)
                self.assertTrue((github / "agents" / "qa-agent.agent.md").exists())
                result = self.run_install(runtime, executable, library, project, home, "Repository", profiles=["dev"])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn("Kept (edited locally", result.stdout)
                self.assertEqual((github / "skills" / "qa-skill" / "SKILL.md").read_text(), "my edit\n")
                self.assertFalse((github / "agents" / "qa-agent.agent.md").exists())
                self.assertTrue((github / "agents" / "dev-agent.agent.md").exists())

    def test_profile_install_replaces_an_earlier_full_install(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project, home = self.profile_fixture("full-then-profile-" + runtime)
                result = self.run_install(runtime, executable, library, project, home, "Repository")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                github = project / ".github"
                self.assertTrue((github / "agents" / "fixture.agent.md").exists())
                result = self.run_install(runtime, executable, library, project, home, "Repository", profiles=["qa"])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(self.installed(github), {
                    "qa-agent.agent.md", "common-skill", "qa-skill",
                    "common.instructions.md", "testing.instructions.md"})

    def test_profile_target_needs_explicit_profile_or_all(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project, home = self.profile_fixture("guard-" + runtime)
                github = project / ".github"
                self.run_install(runtime, executable, library, project, home, "Repository", profiles=["qa"])
                result = self.run_install(runtime, executable, library, project, home, "Repository")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("role profile", result.stderr)
                self.assertFalse((github / "agents" / "fixture.agent.md").exists())
                mixed = self.run_install(runtime, executable, library, project, home, "Repository", profiles=["all", "qa"])
                self.assertNotEqual(mixed.returncode, 0)
                self.assertIn("cannot be combined", mixed.stderr)
                result = self.run_install(runtime, executable, library, project, home, "Repository", profiles=["all"])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertTrue((github / "agents" / "fixture.agent.md").exists())
                self.assertFalse((github / ".knab-agents-state" / "profile").exists())
                result = self.run_install(runtime, executable, library, project, home, "Repository")
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_bad_profile_input_fails_before_writing(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project, home = self.profile_fixture("bad-" + runtime)
                result = self.run_install(runtime, executable, library, project, home, "Repository", profiles=["nope"])
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Unknown profile", result.stderr)
                result = self.run_install(runtime, executable, library, project, home, "Repository", profiles=["../qa"])
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Invalid profile name", result.stderr)
                (library / ".github" / "profiles" / "broken.profile").write_text(
                    "description: Broken\nagent: ghost\n", encoding="utf-8")
                result = self.run_install(runtime, executable, library, project, home, "Repository", profiles=["qa", "broken"])
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("not in the catalog", result.stderr)
                self.assertFalse((project / ".github").exists())

    def test_profile_conflict_with_project_instruction_preserves_everything(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, project, home = self.profile_fixture("conflict-" + runtime)
                own = project / ".github" / "instructions" / "common.instructions.md"
                own.parent.mkdir(parents=True)
                own.write_text("project rules\n", encoding="utf-8")
                result = self.run_install(runtime, executable, library, project, home, "Repository", profiles=["qa"])
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Conflict:", result.stderr)
                self.assertEqual(own.read_text(), "project rules\n")
                self.assertFalse((project / ".github" / "agents").exists())

    def test_list_profiles_names_every_profile(self):
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                library, _, _ = self.profile_fixture("list-" + runtime)
                if runtime == "powershell":
                    script = library / "scripts" / "install-local-assets.ps1"
                    command = [executable, "-NoProfile", "-NonInteractive", "-File", str(script), "-ListProfiles"]
                else:
                    script = library / "scripts" / "install-local-assets.sh"
                    command = [executable, bash_path(script), "--list-profiles"]
                result = subprocess.run(command, capture_output=True, text=True, timeout=300)
                self.assertEqual(result.returncode, 0, result.stderr)
                for name in ("core", "dev", "qa", "all"):
                    self.assertRegex(result.stdout, r"(?m)^" + name + r"\s")
                self.assertIn("Developers", result.stdout)

    def test_real_catalog_profile_preview(self):
        def entries(name):
            found = {"agent": set(), "skill": set()}
            text = (ROOT / ".github" / "profiles" / f"{name}.profile").read_text(encoding="utf-8")
            for line in text.splitlines():
                key, _, value = line.split("#", 1)[0].partition(":")
                if key.strip() in found:
                    found[key.strip()].add(value.strip())
            return found
        core, role = entries("core"), entries("java-dev")
        agents, skills = core["agent"] | role["agent"], core["skill"] | role["skill"]
        for runtime, executable in self.runtimes:
            with self.subTest(runtime=runtime):
                _, project, home = self.fixture("real-profile-" + runtime)
                result = self.run_install(runtime, executable, ROOT, project, home, "Repository", True, ["java-dev"])
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn(f"{len(agents)} agent(s), {len(skills)} skill(s)", result.stdout)
                self.assertIn("java-reviewer.agent.md", result.stdout)
                self.assertNotIn("appian-qa-testing", result.stdout)
                self.assertFalse((project / ".github").exists())


class HeadlessTests(unittest.TestCase):
    """Headless mode: whole catalog minus the exclusion manifest into a CI work tree."""

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="knab-headless-test-")
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name).resolve()
        self.runtimes = []
        if find_powershell():
            self.runtimes.append(("powershell", find_powershell()))
        if find_bash():
            self.runtimes.append(("bash", find_bash()))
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
