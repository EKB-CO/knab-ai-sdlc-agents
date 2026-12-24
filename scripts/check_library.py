#!/usr/bin/env python3
"""Check the library the way it is used: .github/ and java/ installed together.

  python3 scripts/check_library.py

Copies the library to a temporary folder, combines both roots there with the real installer, then runs the
conversion kit verifier and every node test on the result, at the same time. The repository is only read.
Needs Python 3.9+, Node 20+, and Bash (or PowerShell on Windows).
"""
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LIBRARY = Path(__file__).resolve().parent.parent
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store", "node_modules")


def installer(project: Path) -> list[str]:
    if os.name == "nt":
        return ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File",
                str(LIBRARY / "scripts" / "install-local-assets.ps1"), "-Scope", "Repository", "-RepositoryPath", str(project)]
    return ["bash", str(LIBRARY / "scripts" / "install-local-assets.sh"), "repository", str(project)]


def assemble(project: Path) -> None:
    for item in LIBRARY.iterdir():
        if item.name in {".git", ".github"}:
            continue
        if item.is_dir():
            shutil.copytree(item, project / item.name, ignore=IGNORE)
        else:
            shutil.copy2(item, project / item.name)
    result = subprocess.run(installer(project), capture_output=True, text=True)
    if result.returncode:
        sys.exit(f"The installer failed:\n{result.stdout}{result.stderr}")
    # Agents and skills are installed; the rest of .github/ (instructions, workflows) is not part of this scope.
    for root in (LIBRARY / ".github", LIBRARY / "java"):
        for item in root.iterdir():
            if item.name in {"agents", "skills"} or (root.name == "java" and item.name != "instructions"):
                continue
            if item.is_dir():
                shutil.copytree(item, project / ".github" / item.name, ignore=IGNORE, dirs_exist_ok=True)
            else:
                shutil.copy2(item, project / ".github" / item.name)


def run(project: Path, name: str, command: list[str]) -> tuple[str, int, str]:
    # Some tests refuse linked paths, and the default temporary folder of macOS is behind a link.
    temporary = project.parent / f"tmp-{name}"
    temporary.mkdir()
    env = {**os.environ, "TMPDIR": str(temporary), "TEMP": str(temporary), "TMP": str(temporary)}
    result = subprocess.run(command, cwd=project, env=env, capture_output=True, text=True,
                            encoding="utf-8", errors="replace")
    return name, result.returncode, result.stdout + result.stderr


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="knab-check-") as folder:
        project = Path(folder).resolve() / "library"
        project.mkdir()
        assemble(project)
        jobs = {"verify-conv-kit": ["node", "conversion-kit/scripts/verify-conv-kit.mjs"]}
        for tests in sorted({t.parent for t in project.rglob("*.test.mjs") if "java" != t.relative_to(project).parts[0]}):
            relative = tests.relative_to(project)
            name = "-".join(p for p in relative.parts if p not in {".github", "skills", "scripts"})
            jobs[name] = ["node", "--test", *(t.relative_to(project).as_posix() for t in sorted(tests.glob("*.test.mjs")))]
        with ThreadPoolExecutor(4) as pool:
            results = list(pool.map(lambda job: run(project, *job), jobs.items()))
    for name, code, output in results:
        counts = [line.split(" ", 1)[-1] for line in output.splitlines()
                  if line.split(" ", 1)[-1].startswith(("tests ", "pass ", "fail "))]
        print(f"{'ok    ' if code == 0 else 'FAILED'} {name} {', '.join(counts)}".rstrip())
        if code:
            print(output)
    return 1 if any(code for _, code, _ in results) else 0


if __name__ == "__main__":
    sys.exit(main())
