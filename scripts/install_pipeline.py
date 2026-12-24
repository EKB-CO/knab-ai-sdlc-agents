#!/usr/bin/env python3
"""Install the knab headless pipeline (GitHub Actions + Jira + Copilot + dmtools-dart) into a project.

    python scripts/install_pipeline.py PROJECT_PATH --values factory.values.json \
        [--mode vendored|referenced] [--stack java|angular] [--dry-run]

Local laptop tool (Windows/macOS/Linux, stdlib only). It writes plain files; it never commits,
pushes, sets secrets/variables, dispatches workflows or runs dmtools. The files it installs are
Linux-runner/bash only.

Ownership classes (recorded in PROJECT/.knab-pipeline-manifest.json):
  managed  library-owned; updated only while the project copy is unmodified since the last install
  seed     copied once, then project-owned; never overwritten
Existing files that differ are reported as conflicts and left untouched (exit code 2).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parent.parent
TPL = LIB / "templates" / "client-repo"
MANIFEST = ".knab-pipeline-manifest.json"
PLACEHOLDER = re.compile(r"\{\{([A-Z_]+)\}\}")

DEFAULTS = {
    "base_branch": "main",
    "runs_on": "ubuntu-latest",
    "ci_workflow_name": "CI",
    "ci_workflow_file": "ci.yml",
    "ci_required_contexts": "test",
    "build_command": "<project build and test command>",
    "status_in_progress": "In progress",
    "status_in_review": "In Review",
    "status_in_rework": "In Rework",
    "status_ready_for_testing": "Ready for Testing",
    "status_ready": "'To Do', 'Ready For Development'",
    "library_path": ".knab-agents",
    "library_repository": "",
    "library_ref": "",
    "upstream_ref": "",
}
REUSABLE = ["knab-jira-teammate.yml", "knab-jira-sm.yml", "knab-jira-rework-signal.yml"]
STUBS = ["jira-teammate.yml", "jira-sm.yml", "jira-rework-signal.yml", "merge-trigger.yml", "sm-kicker.yml"]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_values(path: Path, stack: str, mode: str) -> dict:
    values = dict(DEFAULTS)
    stack_file = LIB / "templates" / "client-repo" / "stacks" / f"{stack}.json"
    if not stack_file.is_file():
        sys.exit(f"unknown stack '{stack}' (no {stack_file.name}); available: "
                 + ", ".join(p.stem for p in (TPL / "stacks").glob("*.json")))
    values.update({k: v for k, v in json.loads(stack_file.read_text("utf-8")).items() if k != "notes"})
    values.update(json.loads(path.read_text("utf-8")))
    if not values.get("jira_project"):
        sys.exit("values: jira_project is required")
    values["stack"] = stack
    values["mode"] = mode
    if mode == "vendored":
        values["fetch_library"] = "false"
        pre = "./.github/workflows/"
        suffix = ""
    else:
        if not values["library_ref"] or not values["library_repository"]:
            sys.exit("referenced mode needs library_repository (owner/name) and library_ref (pin a SHA)")
        values["fetch_library"] = "true"
        pre = f"{values['library_repository']}/.github/workflows/"
        suffix = f"@{values['library_ref']}"
    values["workflow_teammate"] = f"{pre}knab-jira-teammate.yml{suffix}"
    values["workflow_sm"] = f"{pre}knab-jira-sm.yml{suffix}"
    values["workflow_rework_signal"] = f"{pre}knab-jira-rework-signal.yml{suffix}"
    values["sm_config"] = ".dmtools/runners/generic/jira-sm.json"
    values["runs_on_json"] = values["runs_on"] if values["runs_on"].startswith(("[", '"')) else json.dumps(values["runs_on"])
    return values


def render(text: str, values: dict, name: str) -> str:
    table = {k.upper(): str(v) for k, v in values.items()}
    table["RUNS_ON"] = values["runs_on_json"]
    table["RUNNERS_DIR"] = values["runners_dir"]
    table["FETCH_LIBRARY"] = values["fetch_library"]
    missing = set()

    def sub(m):
        key = m.group(1)
        if key not in table:
            missing.add(key)
            return m.group(0)
        return table[key]

    out = PLACEHOLDER.sub(sub, text)
    if missing:
        sys.exit(f"{name}: no value for placeholders {sorted(missing)}")
    return out


def plan_files(values: dict, project: Path):
    """Yield (relative target, bytes, class)."""
    stack = values["stack"]
    t = TPL
    for n in STUBS:
        if n in ("merge-trigger.yml", "sm-kicker.yml") and not values["upstream_ref"]:
            print(f"warning: upstream_ref not set; skipping stub {n} (pin dmtools-agentic-workflows to a reviewed SHA)")
            continue
        yield f".github/workflows/{n}", render((t / "workflows" / n).read_text("utf-8"), values, n).encode(), "seed"
    if values["mode"] == "vendored":
        for n in REUSABLE:
            yield f".github/workflows/{n}", (LIB / ".github" / "workflows" / n).read_bytes(), "managed"
        yield from library_copy(values)
    yield ".dmtools/config.js", render((t / "dmtools/config.js").read_text("utf-8"), values, "config.js").encode(), "seed"
    yield (".dmtools/runners/generic/jira-sm.json",
           render((t / "dmtools/runners/generic/jira-sm.json").read_text("utf-8"), values, "jira-sm.json").encode(), "managed")
    yield ".dmtools/runners/generic/recover-merged-pr.json", (t / "dmtools/runners/generic/recover-merged-pr.json").read_bytes(), "managed"
    for p in sorted((t / "dmtools/js").glob("*.js")):
        yield f".dmtools/js/{p.name}", p.read_bytes(), "managed"
    for p in sorted((t / "dmtools/runners" / stack).glob("*.json")):
        yield f".dmtools/runners/{stack}/{p.name}", p.read_bytes(), "seed"
    for p in sorted((t / "dmtools/instructions" / stack).glob("*.md")):
        yield f".dmtools/instructions/{stack}/{p.name}", p.read_bytes(), "seed"
    if not (project / ".github/instructions/ci-gate.instructions.md").exists():
        yield (".github/instructions/ci-gate.instructions.md",
               render((t / "ci-gate.instructions.md.tmpl").read_text("utf-8"), values, "ci-gate").encode(), "seed")


def excluded_names() -> set:
    f = LIB / ".github" / "headless-excluded.txt"
    names = set()
    for line in f.read_text("utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if line:
            names.add(line)
    return names


def library_copy(values: dict):
    """Vendored library subset: pipeline scripts, installer, headless catalog minus the excluded names."""
    base = values["library_path"].strip("/")
    skip = excluded_names()
    yield f"{base}/.github/headless-excluded.txt", (LIB / ".github/headless-excluded.txt").read_bytes(), "managed"
    yield f"{base}/scripts/install-local-assets.sh", (LIB / "scripts/install-local-assets.sh").read_bytes(), "managed"
    for p in sorted((LIB / "scripts/pipeline").rglob("*")):
        if p.is_file():
            yield f"{base}/scripts/pipeline/{p.relative_to(LIB / 'scripts/pipeline').as_posix()}", p.read_bytes(), "managed"
    seen = set()
    for cat in (LIB / ".github", LIB / "java"):  # the Java team's assets are vendored into the same .github/ copy
        for sub in ("agents", "skills", "instructions"):
            for p in sorted((cat / sub).rglob("*")):
                if not p.is_file():
                    continue
                rel = p.relative_to(cat).as_posix()
                parts = rel.split("/")
                stem = parts[1].removesuffix(".agent.md") if sub == "agents" else parts[1]
                if stem in skip or rel in skip:
                    continue
                if rel in seen:
                    sys.exit(f"Asset exists in both .github/ and java/: {rel}. Keep only one.")
                seen.add(rel)
                yield f"{base}/.github/{rel}", p.read_bytes(), "managed"


def checklist(values: dict) -> str:
    return f"""
Next steps (nothing below was executed):
  Repository variables : DMTOOLS_VERSION, COPILOT_CLI_VERSION, AGENTS_VERSION (pin tested versions; 'latest' is opt-in),
                         JIRA_BASE_PATH, JIRA_EMAIL, COPILOT_MODEL, JIRA_SM_ENABLED=false until the dry run is reviewed,
                         MERGE_TRIGGER_ENABLED=false
  Repository secrets   : JIRA_API_TOKEN, COPILOT_GITHUB_TOKEN, PAT_TOKEN (or SOURCE_GITHUB_TOKEN); optional APP_ID/APP_PRIVATE_KEY
  Example              : gh variable set DMTOOLS_VERSION --body <tag> ; gh secret set JIRA_API_TOKEN   (value read from a prompt)
  Rollout              : 1) commit the files  2) run 'Jira SM' manually with dryRun=true and check the rule list
                         3) set JIRA_SM_ENABLED=true  4) put one throwaway ticket in the ready status
  Project-owned files  : fill .github/instructions/ci-gate.instructions.md and review {values['runners_dir']}/*.json
  Mode                 : {values['mode']}; stack: {values['stack']}
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project")
    ap.add_argument("--values", required=True, type=Path)
    ap.add_argument("--mode", choices=["vendored", "referenced"], default="vendored")
    ap.add_argument("--stack", default="java")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    project = Path(a.project).resolve()
    if not project.is_dir():
        sys.exit(f"project path not found: {project}")
    values = load_values(a.values, a.stack, a.mode)
    values["runners_dir"] = values.get("runners_dir", f".dmtools/runners/{a.stack}")

    mpath = project / MANIFEST
    manifest = json.loads(mpath.read_text("utf-8")) if mpath.is_file() else {"files": {}}
    files = manifest["files"]
    created = updated = same = kept = 0
    conflicts: list[str] = []
    new_files = dict(files)

    for rel, data, cls in plan_files(values, project):
        dest = project / rel
        digest = sha(data)
        if not dest.exists():
            action = "create"
        else:
            cur = sha(dest.read_bytes())
            if cur == digest:
                same += 1
                new_files[rel] = {"class": cls, "sha256": digest}
                continue
            if cls == "seed":
                kept += 1
                print(f"keep      {rel}  (project-owned, differs from template)")
                continue
            if files.get(rel, {}).get("sha256") == cur:
                action = "update"
            else:
                conflicts.append(rel)
                print(f"CONFLICT  {rel}  (modified or not installed by this tool; left untouched)")
                continue
        print(f"{action:9} {rel}  [{cls}]")
        created += action == "create"
        updated += action == "update"
        if not a.dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            if rel.endswith(".sh"):
                dest.chmod(0o755)
        new_files[rel] = {"class": cls, "sha256": digest}

    print(f"\n{'DRY RUN: ' if a.dry_run else ''}{created} created, {updated} updated, {same} identical, "
          f"{kept} project-owned kept, {len(conflicts)} conflicts")
    if not a.dry_run:
        manifest.update({"mode": values["mode"], "stack": values["stack"], "files": new_files})
        mpath.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", "utf-8")
    print(checklist(values))
    return 2 if conflicts else 0


if __name__ == "__main__":
    sys.exit(main())
