#!/usr/bin/env python3
"""Runs Spotless, Checkstyle and Error Prone on changed Java files and prints a short report.

  lint.py [fix] [--all] [--base REF] [--project DIR] [--spotless-limit N]

By default it only checks and changes no source files. "fix" applies Spotless, then checks.
Exit codes: 0 clean, 1 findings, 2 not checked (nothing to check, broken build, a tool did not run).
"""
from __future__ import annotations

import argparse
import difflib
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Only for Spotless: "fix" formats every file anyway. Checkstyle and Error Prone findings are never cut.
SPOTLESS_LIMIT = 10  # files, the default of --spotless-limit
PLACES = 10  # line ranges per file
JAVAC = re.compile(r"^(?P<file>/.+\.java):(?P<line>\d+): (?P<kind>warning|error): (?:\[(?P<rule>[A-Z]\w+)\] )?(?P<msg>.*)$")


class NotChecked(Exception):
    pass


def git(root: Path, *args: str) -> str | None:
    r = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else None


def gradle_root(start: Path) -> Path:
    for d in (start, *start.parents):
        if (d / "gradlew").exists():
            return d
    raise NotChecked(f"no gradlew in {start} or above: only Gradle projects with a wrapper are supported")


def find_base(root: Path) -> str | None:
    head = git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    for ref in (head, "origin/main", "origin/master", "main", "master"):
        if ref and git(root, "rev-parse", "--verify", "--quiet", ref + "^{commit}"):
            return ref
    return None


def select_files(root: Path, everything: bool, base: str | None) -> tuple[list[Path], str]:
    def java(paths):
        return sorted({p.resolve() for p in paths if p.suffix == ".java" and p.is_file()})

    if everything or git(root, "rev-parse", "HEAD") is None:
        def generated(p):  # a package may be called "build", a folder above src may not
            parts = p.relative_to(root).parts
            return "build" in parts[:parts.index("src")]
        return java(p for p in root.glob("**/src/**/*.java") if not generated(p)), "all files"
    base = base or find_base(root)
    since = git(root, "merge-base", base, "HEAD") if base else "HEAD"
    if since is None:
        raise NotChecked(f"unknown base '{base}'")
    names = (git(root, "diff", "--name-only", "--relative", "-z", since) or "").split("\0")
    names += (git(root, "ls-files", "--others", "--exclude-standard", "-z") or "").split("\0")
    return java(root / n for n in names if n), f"files changed since {base or 'HEAD'}"


def java_home() -> str:
    candidates = [os.environ.get("JAVA_HOME")]
    if sys.platform == "darwin":
        r = subprocess.run(["/usr/libexec/java_home", "-v", "21"], capture_output=True, text=True)
        candidates.append(r.stdout.strip())
    for home in filter(None, candidates):
        release = Path(home, "release")
        m = re.search(r'JAVA_VERSION="(\d+)', release.read_text()) if release.exists() else None
        if m and int(m[1]) >= 21:
            return home
    raise NotChecked("JDK 21 or newer is needed: set JAVA_HOME")


def gradle(root: Path, validate: bool, out: Path, *options: str) -> tuple[str, bool]:
    tasks = ["javaLintFormatCheck" if validate else "javaLintFormat", "javaLintCheckstyle", "javaLintErrorProne"]
    cmd = ["sh", str(root / "gradlew"), "--init-script", str(HERE / "lint.init.gradle"), f"-DjavaLint.out={out}",
           f"-DjavaLint.config={HERE / 'checkstyle.xml'}", *options, "--continue", "--console=plain",
           "--no-configuration-cache", *tasks]
    r = subprocess.run(cmd, cwd=root, env={**os.environ, "JAVA_HOME": java_home()},
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    (out / "gradle.log").write_text(r.stdout)
    return r.stdout, r.returncode == 0


# What a linter prints when its version does not fit the code, the JDK or the options of this script.
MISFIT = {
    "Checkstyle": r"CheckstyleException|Could not find com\.puppycrawl\.tools:checkstyle:",
    "Error Prone": r"is not a valid checker name|unhandled exception was thrown by the Error Prone"
                   r"|Could not find com\.google\.errorprone:error_prone_core:",
}


def version_key(version: str) -> list[int]:
    return [int(n) for n in re.findall(r"\d+", version)]


def retry_options(log: str, files: list[Path], out: Path) -> list[str]:
    """What to change after a failed run. Empty when another linter version would not help."""
    if any(not re.search(MISFIT["Error Prone"], msg) for _, _, _, msg in javac_findings(log, files)[1]):
        return []  # the code does not compile
    options = []
    failed = [tool for tool, message in MISFIT.items() if (out / f"own-{tool}.txt").exists() and re.search(message, log)]
    if failed:
        options.append("-DjavaLint.failed=" + ",".join(failed))
    # Two Spotless versions cannot work in one build: use the project's newest version in all modules.
    versions = {r.read_text() for r in out.glob("spotless-*.txt")} - {"unknown"}
    if "SpotlessTaskService" in log and versions:
        options.append(f"-DjavaLint.spotless={max(versions, key=version_key)}")
    return options


def javac_findings(log: str, files: list[Path]):
    wanted = set(files)
    found, compile_errors = set(), set()
    for m in filter(None, map(JAVAC.match, log.splitlines())):
        path = Path(m["file"]).resolve()
        if m["rule"] and path in wanted:
            found.add((path, int(m["line"]), m["rule"], m["msg"]))
        elif m["kind"] == "error" and not m["rule"]:
            compile_errors.add((path, int(m["line"]), "compile", m["msg"]))
    return found, compile_errors


def checkstyle_findings(files: list[Path], out: Path):
    wanted = set(files)
    return {(path, int(e.get("line", 0)), e.get("source").rsplit(".", 1)[-1].removesuffix("Check"), e.get("message"))
            for report in out.glob("checkstyle-*.xml") for f in ET.parse(report).getroot().iter("file")
            if (path := Path(f.get("name")).resolve()) in wanted for e in f.iter("error")}


def places(lines, limit: int | None = None) -> str:
    """5, 9, 12-15: neighbouring lines become a range."""
    ranges = []
    for n in sorted(set(lines)):
        if ranges and n == ranges[-1][1] + 1:
            ranges[-1][1] = n
        else:
            ranges.append([n, n])
    text = [f"{a}" if a == b else f"{a}-{b}" for a, b in ranges]
    return ", ".join(text[:limit]) + (f" and {len(text) - limit} more" if limit and len(text) > limit else "")


def format_lines(source: Path, formatted: Path) -> list[int]:
    """Lines of the source file that Spotless would change."""
    old, new = (f.read_text(encoding="utf-8", errors="replace").splitlines() for f in (source, formatted))
    lines = []
    for op, start, end, _, _ in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if op != "equal":
            lines += range(start + 1, end + 1) if end > start else [min(start + 1, len(old))]
    return lines or [max(1, len(old))]  # only line endings or the last newline differ


def show(root: Path, *tools, limit: int | None = None) -> None:
    """One block per rule: the rule, then file:lines. A message that is not the same everywhere goes to its line."""
    rules = {}
    for items in tools:
        for path, line, rule, msg in sorted(items, key=lambda i: (i[2], i)):
            rules.setdefault(rule, {}).setdefault((path, msg), []).append(line)
    for rule, rows in rules.items():
        spotless = rule == "Spotless"
        messages = {msg for _, msg in rows}
        same = messages.pop() + " " if len(messages) == 1 else ""
        count = f"files: {len(rows)}" if spotless else sum(map(len, rows.values()))
        print(f"[{rule}] {same}({count})")
        for (path, msg), lines in list(rows.items())[:limit if spotless else None]:
            name = path.relative_to(root) if path.is_relative_to(root) else path
            print(f"  {name}:{places(lines, PLACES if spotless else None)}" + ("" if same else f" {msg}"))
        if spotless and limit and len(rows) > limit:
            print(f"  ... and {len(rows) - limit} more files")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", nargs="?", choices=["fix"])
    ap.add_argument("--all", action="store_true", help="check all files, not only changed ones")
    ap.add_argument("--base", help="branch or commit to compare with")
    ap.add_argument("--project", type=Path, default=Path.cwd())
    ap.add_argument("--spotless-limit", type=int, default=SPOTLESS_LIMIT, metavar="N",
                    help="how many Spotless files to list, 0 for all (default: %(default)s)")
    a = ap.parse_args()
    if a.spotless_limit < 0:
        ap.error("--spotless-limit must be 0 or more")
    limit = a.spotless_limit or None
    validate = a.mode != "fix"
    out = Path(tempfile.mkdtemp(prefix="java-lint-")).resolve()
    keep = False
    try:
        root = gradle_root(a.project.resolve())
        files, scope = select_files(root, a.all, a.base)
        if not files:
            raise NotChecked(f"no Java files ({scope}); use --all or --base REF")
        (out / "files.txt").write_text("\n".join(map(str, files)))
        before = {f: f.read_bytes() for f in files}
        log, built = gradle(root, validate, out)
        if not built and (options := retry_options(log, files, out)):
            log, built = gradle(root, validate, out, *options)
        if formatted := [str(f.relative_to(root)) for f in files if f.read_bytes() != before[f]]:
            print(f"REFORMATTED ({len(formatted)}):", *formatted[:limit], sep="\n  ")
            if limit and len(formatted) > limit:
                print(f"  ... and {len(formatted) - limit} more files")

        def listed(name):
            return [line for r in sorted(out.glob(f"{name}-*.txt")) for line in r.read_text().splitlines()]

        found, compile_errors = javac_findings(log, files)
        if compile_errors:
            show(root, compile_errors)
            raise NotChecked("the code does not compile")
        if not built:
            keep = True
            reasons = [r.strip() for r in re.findall(r"\* What went wrong:\n((?:.+\n){1,4})", log)]
            raise NotChecked("Gradle failed: " + ("\n".join(reasons) or "see the log") + f"\nlog: {out / 'gradle.log'}")

        print("TOOLS: " + ", ".join(sorted(set(listed("tools")))))
        unformatted = {Path(source): Path(result) for source, result in (line.split("\t") for line in listed("unformatted"))}
        style = checkstyle_findings(files, out)
        total = len(found) + len(style) + len(unformatted)  # an unformatted file is one finding
        show(root, found, style,
             [(f, n, "Spotless", "not formatted") for f, r in unformatted.items() for n in format_lines(f, r)], limit=limit)

        def missing(name):
            return set(files) - set(map(Path, listed(name)))

        if skipped := missing("covered"):
            raise NotChecked(f"{len(skipped)} files outside the Gradle Java modules, e.g. {min(skipped).relative_to(root)}")
        print((f"FINDINGS: {total}" if total else "CLEAN") + f" | checked {len(files)} file(s) ({scope})"
              + (f", {len(m)} of them only for format (not main sources)" if (m := missing("main")) else "")
              + (f", {len(m)} of them not for format (excluded in the project's Spotless)" if (m := missing("format")) else "")
              + (f", format only of files changed since {', '.join(sorted(set(r)))} (ratchetFrom in the project's Spotless)"
                 if (r := listed("ratchet")) else ""))
        return 1 if total else 0
    except NotChecked as e:
        print(f"NOT CHECKED: {e}")
        return 2
    except Exception as e:  # exit code 1 would mean "findings"
        print(f"NOT CHECKED: java-lint itself failed: {e!r}")
        return 2
    finally:
        if not keep:
            shutil.rmtree(out, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
