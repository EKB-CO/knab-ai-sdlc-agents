#!/usr/bin/env python3
"""Validate the agent/skill catalog under .github/ (stdlib only).

Checks
  1. every agents/*.agent.md has front matter with `name` (== file stem) and a non-empty `description`
  2. every skills/<dir>/ has SKILL.md with `name` (== dir name) and a non-empty `description`
  3. relative markdown links inside a skill resolve to existing files and stay inside .github/skills
     (links to sibling skills are allowed: all skills are installed side by side)
  4. no obvious secrets (private keys, cloud/GitHub/Slack tokens, JWTs, inline passwords) in .github, scripts, docs
Exit code 1 on any error. Run: python scripts/validate-catalog.py [repo-root]
"""
import re
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent).resolve()
gh = root / ".github"
errors = []


def err(path, msg):
    errors.append(f"{path.relative_to(root).as_posix()}: {msg}")


def front_matter(path):
    """Return {key: value} from the leading --- block, or None. Folded/literal blocks count as non-empty."""
    text = path.read_text(encoding="utf-8")
    m = re.match(r"﻿?---\r?\n(.*?)\r?\n---\s*(\r?\n|$)", text, re.S)
    if not m:
        return None
    data, key = {}, None
    for line in m.group(1).splitlines():
        top = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if top:
            key = top.group(1)
            value = top.group(2).strip()
            data[key] = "" if value in (">", "|", ">-", "|-") else value.strip("'\"")
            data[key + "#block"] = value in (">", "|", ">-", "|-")
        elif key and line.strip() and line[:1] in " \t":
            if data.get(key + "#block") or not data.get(key):
                data[key] = (data.get(key, "") + " " + line.strip()).strip()
    return data


def check_meta(path, expected_name):
    fm = front_matter(path)
    if fm is None:
        err(path, "missing front matter (--- block at top of file)")
        return
    if fm.get("name", "") != expected_name:
        err(path, f"front matter name '{fm.get('name', '')}' must equal '{expected_name}'")
    if not fm.get("description", "").strip():
        err(path, "front matter description is empty")


# 1. agents
agents = sorted((gh / "agents").glob("*.agent.md"))
if not agents:
    errors.append(".github/agents: no *.agent.md files found")
for a in agents:
    check_meta(a, a.name[: -len(".agent.md")])

# 2 + 3. skills
LINK = re.compile(r"(?<!\!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
skills = sorted(p for p in (gh / "skills").iterdir() if p.is_dir())
if not skills:
    errors.append(".github/skills: no skill directories found")
for s in skills:
    skill_md = s / "SKILL.md"
    if not skill_md.is_file():
        err(s / "SKILL.md" if False else s, "missing SKILL.md")
        continue
    check_meta(skill_md, s.name)
    for md in s.rglob("*.md"):
        in_fence = False
        for lineno, line in enumerate(md.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
            if in_fence:
                continue
            for target in LINK.findall(line):
                if re.match(r"^([a-z][a-z0-9+.-]*:|#|mailto:)", target, re.I):
                    continue  # external URL or in-page anchor
                rel = target.split("#", 1)[0].split("?", 1)[0]
                if not rel:
                    continue
                dest = (md.parent / rel).resolve()
                try:
                    dest.relative_to((gh / "skills").resolve())  # sibling skills are installed side by side
                except ValueError:
                    err(md, f"line {lineno}: link '{target}' leaves .github/skills (not present after install)")
                    continue
                if not dest.exists():
                    err(md, f"line {lineno}: link '{target}' does not resolve")

# 4. secrets
SECRETS = [
    ("private key", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("AWS access key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GitHub token", re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36,}\b|\bgithub_pat_[A-Za-z0-9_]{50,}\b")),
    ("Slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b")),
    ("Google API key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("Basic/Bearer credential", re.compile(r"(?i)\b(?:authorization:\s*)?(?:bearer|basic)\s+[A-Za-z0-9+/=_-]{30,}")),
    ("inline secret assignment", re.compile(
        r"(?i)\b(?:password|passwd|secret|api[_-]?key|token)\b\s*[:=]\s*[\"']?(?!\$|<|\{|your|xxx|\*|changeme|example|placeholder|none|null|true|false)[A-Za-z0-9/+_=-]{16,}[\"']?")),
]
TEXT_SUFFIXES = {".md", ".txt", ".json", ".yml", ".yaml", ".sh", ".ps1", ".py", ".js", ".mjs", ".ts", ".properties", ".xml", ".toml", ".cfg", ".env"}
scan_roots = [gh, root / "scripts", root / "docs", root / "templates", root / "conversion-kit", root / "migrations", root / "specs"]
for base in scan_roots:
    if not base.exists():
        continue
    for f in base.rglob("*"):
        if not f.is_file() or f.suffix.lower() not in TEXT_SUFFIXES or f.resolve() == Path(__file__).resolve():
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for label, rx in SECRETS:
                if rx.search(line):
                    err(f, f"line {lineno}: possible {label}")

# 5. role profiles (.github/profiles/*.profile)
PROFILE_KEYS = {"description", "agent", "skill", "instruction"}
agent_names = {a.name[: -len(".agent.md")] for a in agents}
skill_names = {s.name for s in skills}
instr_root = gh / "instructions"
instr_files = {p.relative_to(instr_root).as_posix() for p in instr_root.rglob("*") if p.is_file()} if instr_root.is_dir() else set()
profiles = {}  # name -> {"agent": [], "skill": [], "instruction": [], "include": []}
for pf in sorted((gh / "profiles").glob("*.profile")) if (gh / "profiles").is_dir() else []:
    entry = profiles[pf.stem] = {k: [] for k in PROFILE_KEYS}
    for lineno, raw in enumerate(pf.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        key, sep, value = line.partition(":")
        key, value = key.strip(), value.strip()
        if not sep or key not in PROFILE_KEYS or not value:
            err(pf, f"line {lineno}: expected 'agent|skill|instruction|description: value', got '{raw.strip()}'")
            continue
        if value in entry[key] and key != "description":
            err(pf, f"line {lineno}: duplicate {key} '{value}'")
        entry[key].append(value)
        if key == "agent" and value not in agent_names:
            err(pf, f"line {lineno}: unknown agent '{value}'")
        elif key == "skill" and value not in skill_names:
            err(pf, f"line {lineno}: unknown skill '{value}'")
        elif key == "instruction":
            hit = any(f.startswith(value) for f in instr_files) if value.endswith("/") else value in instr_files
            if not hit:
                err(pf, f"line {lineno}: unknown instruction '{value}'")
    if not entry["description"]:
        err(pf, "missing 'description:' line")


def resolved(name):
    """Profile contents plus core, which every role installs."""
    return {k: set(profiles[name][k]) | set(profiles["core"][k]) for k in ("agent", "skill", "instruction")}


if profiles:
    if "core" not in profiles:
        errors.append(".github/profiles: missing core.profile")
    for kind, names in (("agent", agent_names), ("skill", skill_names)):
        listed = set().union(*(set(p[kind]) for p in profiles.values()))
        for missing in sorted(names - listed):
            errors.append(f".github/profiles: {kind} '{missing}' is not listed in any profile")
    word = lambda n: re.compile(r"(?<![\w-])" + re.escape(n) + r"(?![\w-])")
    for pname in profiles:
        contents = resolved(pname)
        pf = gh / "profiles" / f"{pname}.profile"
        # An agent that names a skill needs it; a skill that links a sibling skill needs it.
        for a in sorted(contents["agent"] & agent_names):
            text = (gh / "agents" / f"{a}.agent.md").read_text(encoding="utf-8")
            for s in sorted(skill_names - contents["skill"]):
                if word(s).search(text):
                    err(pf, f"agent '{a}' uses skill '{s}', which this profile does not install")
        for s in sorted(contents["skill"] & skill_names):
            for md in (gh / "skills" / s).rglob("*.md"):
                for target in LINK.findall(md.read_text(encoding="utf-8")):
                    if re.match(r"^([a-z][a-z0-9+.-]*:|#|mailto:)", target, re.I):
                        continue
                    dest = (md.parent / target.split("#", 1)[0].split("?", 1)[0]).resolve()
                    try:
                        sibling = dest.relative_to((gh / "skills").resolve()).parts[0]
                    except (ValueError, IndexError):
                        continue
                    if sibling != s and sibling in skill_names and sibling not in contents["skill"]:
                        err(pf, f"skill '{s}' links skill '{sibling}' ({md.relative_to(root).as_posix()}), which this profile does not install")

for e in errors:
    print(f"ERROR {e}")
print(f"Checked {len(agents)} agent(s), {len(skills)} skill(s), {len(profiles)} profile(s); {len(errors)} problem(s).")
sys.exit(1 if errors else 0)
