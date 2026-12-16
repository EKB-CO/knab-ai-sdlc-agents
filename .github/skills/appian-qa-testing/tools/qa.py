#!/usr/bin/env python3
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import re
import shutil
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PHASES = ("Given", "When", "Then")
STATUSES = {"PASS", "FAIL", "BLOCKED", "NOT_RUN", "OBSERVED"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprint(paths, root):
    entries = [(p.relative_to(root).as_posix(), digest(p)) for p in set(paths)]
    return hashlib.sha256(json.dumps(sorted(entries)).encode()).hexdigest()


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(value, str):
        value = json.dumps(value, indent=2, ensure_ascii=False) + "\n"
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                     delete=False) as handle:
        tmp = Path(handle.name)
        try:
            handle.write(value)
            handle.close()
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)


def within(base, path):
    result = (base / path).resolve()
    require(result.is_relative_to(base), "Path escapes the project")
    return result


def release(project, app, directory):
    handoff_path = directory / "handoff.json"
    handoff = load(handoff_path)
    require(handoff["application"] == app and handoff["schemaVersion"] == "1.0"
            and handoff["verification"]["status"] == "complete"
            and handoff["verification"]["passed"] is True, "BA verification has not passed")
    resolve = lambda path: within(project, directory / path)
    inventory = resolve(handoff["inventory"]["path"])
    registry = resolve(handoff["registry"]["path"])
    for path, key in ((inventory, "inventory"), (registry, "registry")):
        require(digest(path) == handoff[key]["hash"], f"Stale BA {key} handoff")
    index = resolve(handoff["stories"]["index"])
    paths = [resolve(path) for path in handoff["stories"]["paths"]]
    stories = load(index)
    if isinstance(stories, dict) and "stories" in stories:
        stories = stories["stories"]
    if isinstance(stories, list):
        stories = {record["id"]: record for record in stories}
    require(isinstance(stories, dict), "Invalid story index")
    ready = {key for key, row in stories.items() if row["status"] == "ready"}
    require(bool(ready) and all(re.fullmatch(rf"{app}-US-[ABCD]-\d+\.\d+", key)
                                for key in ready), "No valid ready stories")
    headings = {path.stem: set(re.findall(r"^#{2,6}\s+(\S+)",
                                          path.read_text(encoding="utf-8"), flags=re.M))
                for path in paths}
    types = {"A": "capability", "B": "behavior", "C": "data", "D": "integration"}
    for key in ready:
        _, _, kind, number = key.split("-", 3)
        heading = headings.get(f"{app}-stories-{types[kind]}", set())
        require(any(re.search(rf"(^|-)US-{re.escape(number)}$", token) for token in heading)
                or any(key in ids for ids in headings.values()),
                f"Ready story missing from released Markdown: {key}")
    data = load(inventory)
    require(data["schemaVersion"] == "3.0", "Expected BA inventory v3")
    registers = ("objects", "businessRules", "stateModels", "executionPatterns", "testBasis",
                 "journeys", "personas", "capabilities", "externalInterfaces", "couplings")
    ids = {row["id"] for register in registers for row in data.get(register, []) if "id" in row}
    transitions = {item["id"] for row in data.get("stateModels", [])
                   for item in row.get("transitions", []) if "id" in item}
    rules_paths = transitions | {row["id"] for row in data.get("businessRules", [])}
    return {
        "basis": fingerprint([handoff_path, inventory, registry, index, *paths], project),
        "ready": ready, "draft": sorted(set(stories) - ready), "ids": ids | transitions,
        "issues": {row["code"] for row in load(registry)["knownIssues"]},
        "rulesPaths": rules_paths,
    }


def text(value):
    return (isinstance(value, str) and value == value.strip() and bool(value)
            and all(c.isprintable() for c in value) and not value.startswith(("@", "#", '"""', "```", "|")))


def catalog(path, app, basis):
    value = load(path)
    require(value["schemaVersion"] == 1 and value["application"] == app
            and value["basis"] == basis["basis"], "Catalog does not match the BA release")
    rows = value["scenarios"]
    require(isinstance(rows, list) and rows, "Empty QA catalog")
    seen = set()
    for row in rows:
        sid = row["id"]
        require(re.fullmatch(rf"SC-{app}-[0-9]{{4,}}", sid) and sid not in seen,
                f"Invalid or duplicate scenario ID: {sid}")
        seen.add(sid)
        for field, allowed in (("storyIds", basis["ready"]), ("inventoryIds", basis["ids"]),
                               ("knownIssueIds", basis["issues"])):
            links = row[field]
            require(isinstance(links, list) and (links or field == "knownIssueIds")
                    and len(links) == len(set(links)) and set(links) <= allowed
                    and all(re.fullmatch(r"[\w.-]+", link) for link in links),
                    f"{sid}: bad {field}")
        require(all(text(row[field]) for field in ("title", "actor", "fixture"))
                and row["kind"] in {"contract", "investigate"}
                and row["confidence"] in {"low", "high"}, f"{sid}: invalid scenario metadata")
        require(set(row["steps"]) == set(PHASES), f"{sid}: expected Given, When and Then")
        for phase in PHASES:
            steps = row["steps"][phase]
            require(isinstance(steps, list) and steps and all(map(text, steps)),
                    f"{sid}: invalid {phase} steps")
    return sorted(rows, key=lambda row: row["id"])


def feature(app, rows):
    lines = [f"Feature: {app} business behavior"]
    for row in rows:
        if row["kind"] != "contract":
            continue
        tags = [row["id"], "contract", *row["storyIds"], *row["inventoryIds"], *row["knownIssueIds"]]
        lines += ["", "  " + " ".join(f"@{tag}" for tag in dict.fromkeys(tags)),
                  f"  Scenario: {row['id']} {row['title']}"]
        for phase in PHASES:
            for i, step in enumerate(row["steps"][phase]):
                lines.append(f"    {phase if i == 0 else 'And'} {step}")
    return "\n".join(lines) + "\n"


def sample(rows, seed, share):
    require(0.01 <= share <= 0.1, "High confidence sample must be 1–10%")
    rng = random.Random(seed)
    low, strata = [], {}
    for row in rows:
        if row["confidence"] == "low":
            low.append(row["id"])
        else:
            strata.setdefault((row["actor"], row["kind"]), []).append(row["id"])
    for group in strata.values():
        rng.shuffle(group)
    groups = list(strata.values())
    rng.shuffle(groups)
    count = math.ceil(sum(map(len, groups)) * share)
    picks = []
    while len(picks) < count:
        for group in groups:
            if group:
                picks.append(group.pop())
            if len(picks) == count:
                break
    return {"seed": seed, "highConfidenceShare": share,
            "lowConfidence": low, "highConfidenceSample": sorted(picks)}


def runner_results(report, rows):
    results = {row["id"]: "NOT_RUN" for row in rows}
    contracts = {row["id"] for row in rows if row["kind"] == "contract"}
    seen = set()

    def visit(suite):
        for child in suite.get("suites", []):
            visit(child)
        for spec in suite.get("specs", []):
            match = re.match(r"^(SC-[A-Z0-9]+-\d+) ", spec["title"])
            require(match is not None, "Runner spec has no scenario ID")
            sid = match[1]
            require(sid in contracts and sid not in seen and len(spec["tests"]) == 1,
                    f"{sid}: unexpected or duplicate runner test")
            seen.add(sid)
            test = spec["tests"][0]
            attempts = [attempt["status"] for attempt in test["results"]]
            if test["expectedStatus"] != "passed" or not attempts:
                results[sid] = "BLOCKED"
            elif any(s in {"failed", "timedOut"} for s in attempts):
                results[sid] = "FAIL"
            elif attempts == ["passed"] and test["status"] == "expected":
                results[sid] = "PASS"
            else:
                results[sid] = "BLOCKED"

    visit(report)
    if report.get("errors"):
        results = {sid: "BLOCKED" if sid in contracts else status for sid, status in results.items()}
    return results


def compare(source, target, contracts, reviews, differences):
    require(source["system"] == "appian" and target["system"] == "java"
            and all(source[key] == target[key] for key in ("suite", "fixture", "application")),
            "Runs must use the same app, suite and fixture revision")
    require(source.get("pendingDiscrepancies") is False
            and set(source["results"]) == set(target["results"])
            and all(source["results"].get(sid) == "PASS" for sid in contracts),
            "Reference is not a full stable Appian run")
    result = {}
    for sid in sorted(contracts):
        status = target["results"][sid]
        review = reviews.get(sid, {})
        verdict = "Unresolved"
        if status == "PASS":
            verdict = "Match"
        elif status == "FAIL" and all(text(review.get(key)) for key in ("reviewedBy", "evidence")):
            if review.get("kind") == "behavior-mismatch":
                verdict = "Migration defect"
            elif review.get("kind") == "platform-difference":
                approval = differences.get(review.get("differenceId"), {})
                if approval.get("scenarioId") == sid and text(approval.get("approvedBy")):
                    verdict = "Platform difference"
        result[sid] = verdict
    return result


def automation(qa, suite, max_loops=3):
    """Status of the independent automation review for the current suite fingerprint."""
    require(1 <= max_loops <= 10, "Review loop limit must be 1-10")
    review_path = within(qa, "automation/review.json")
    if not review_path.exists():
        return {"status": "review", "round": 0, "open": []}
    review = load(review_path)
    rounds = review["round"]
    findings = review["findings"]
    limitations = review.get("limitations", [])
    require(isinstance(rounds, int) and rounds >= 1 and text(review["reviewedBy"])
            and isinstance(findings, list)
            and isinstance(limitations, list) and all(map(text, limitations)),
            "Invalid automation review")
    for item in findings:
        require(text(item.get("id")) and item.get("severity") in {"high", "medium", "low"}
                and item.get("status") in {"open", "fixed", "accepted"}
                and text(item.get("issue")), "Invalid automation review finding")
        require(item["status"] != "accepted" or text(item.get("acceptedBy")),
                f"{item['id']}: accepted finding needs acceptedBy")
    unverified = sorted(item["id"] for item in findings
                        if item["status"] == "fixed" and not text(item.get("verification")))
    open_ids = sorted({item["id"] for item in findings if item["status"] == "open"} | set(unverified))
    state = {"round": rounds, "open": open_ids}
    if unverified:
        state["missingVerification"] = unverified
    if review["suite"] != suite:
        status = "escalate" if open_ids and rounds >= max_loops else "review"
        return {**state, "status": status, "stale": True, "nextRound": rounds + 1 if open_ids else 1}
    if open_ids:
        return {**state, "status": "escalate" if rounds >= max_loops else "rework"}
    approval_path = within(qa, "automation/approval.json")
    if approval_path.exists():
        approval = load(approval_path)
        if (approval.get("suite") == suite and approval.get("reviewHash") == digest(review_path)
                and approval.get("reviewPassed") is True and text(approval.get("approvedBy"))):
            return {**state, "status": "approved"}
    return {**state, "status": "awaiting-approval"}


def run_dir(qa, name):
    require(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", name), "Invalid run identifier")
    directory = qa / "runs" / name
    require(within(qa, directory) == directory, "Refusing a symlinked run directory")
    return directory


def approved(record, fields):
    return text(record.get("approvedBy")) and all(
        type(record.get(key)) is type(value) and record[key] == value for key, value in fields.items())


def human_review(args, title, labels, evidence, approval_path, approval_fields, *,
                 review_hashes=(), review_file=None):
    snapshot = hashlib.sha256(json.dumps([str(approval_path), approval_fields, review_hashes],
                                         sort_keys=True).encode()).hexdigest()
    document = "\n".join([f"# {title}", "", labels, "", *evidence]) + "\n"
    if args.command == "approve":
        require(args.snapshot == snapshot, "Evidence changed after review. Show the review again before approving.")
        if review_file:
            require(review_file.is_file() and review_file.read_text(encoding="utf-8") == document,
                    "Scenario review file is missing or changed. Regenerate it before approving.")
        require(text(args.by), "An approver name is required")
        previous = load(approval_path) if approval_path.exists() else {}
        if not approved(previous, approval_fields):
            write(approval_path, {**approval_fields, "approvedBy": args.by})
        print(f"Recorded {title.lower()} approval.")
        return
    if review_file:
        write(review_file, document)
        print(f"[Open the saved QA review]({review_file.as_uri()})\n")
    print(document, end="")
    print(f"\n<!-- qa-review-snapshot: {snapshot} -->")


def scenario_review(rows, sampled, basis, qa):
    by_id = {row["id"]: row for row in rows}
    size = len(sampled["lowConfidence"]) + len(sampled["highConfidenceSample"])
    yield f"**Manual sample:** {size} of {len(rows)} scenarios. Investigations are not pass/fail tests."
    for key, reason in (("lowConfidence", "Low confidence"),
                        ("highConfidenceSample", "Seeded high-confidence sample")):
        for sid in sampled[key]:
            row = by_id[sid]
            yield f"\n### {sid}: {row['title']}\n"
            yield f"{reason} · {row['kind']} · Actor: {row['actor']} · Fixture: {row['fixture']}"
            yield f"\nStories: {', '.join(row['storyIds'])} · Inventory: {', '.join(row['inventoryIds'])}"
            if row["knownIssueIds"]:
                yield f"\nKnown issues: {', '.join(row['knownIssueIds'])}"
            for phase in PHASES:
                for step in row["steps"][phase]:
                    yield f"- **{phase}:** {step}"
    covered = {story for row in rows if row["kind"] == "contract" for story in row["storyIds"]}
    yield f"\nDraft stories: {', '.join(basis['draft']) or 'none'}."
    yield f"\nReady stories without a contract: {', '.join(sorted(basis['ready'] - covered)) or 'none'}."
    for name in ("review.md", "findings.json"):
        path = within(qa, f"verification/{name}")
        if path.is_file():
            yield f"\n[Independent review evidence ({name})]({name})"


def workflow_status(qa, suite, rows):
    state = automation(qa, suite)
    if state["status"] != "approved":
        return {
            "review": "Prepare or independently review the automation.",
            "rework": "Return the open review findings to the automation engineer.",
            "escalate": "Resolve the open automation findings with human QA.",
            "awaiting-approval": "Review the automation evidence and decide whether to approve.",
        }[state["status"]]
    runs = {"appian": [], "java": []}
    references = []
    contracts = {row["id"] for row in rows if row["kind"] == "contract"}
    for path in sorted(within(qa, "runs").glob("*/run-result.json")):
        directory = run_dir(qa, path.parent.name)
        path = within(directory, path.name)
        result = load(path)
        if result["suite"] != suite or result["run"] != directory.name:
            continue
        runs[result["system"]].append(result["run"])
        approval = within(directory, "reference-approval.json")
        if result["system"] == "appian" and (contracts and all(
                result["results"].get(sid) == "PASS" for sid in contracts)) and approval.is_file():
            record = load(approval)
            if (record.get("resultHash") == digest(path) and record.get("pendingDiscrepancies") is False
                    and text(record.get("approvedBy"))):
                references.append(result["run"])
    lines = ["Automation approved.",
             f"- Appian runs: {', '.join(runs['appian']) or 'none'}",
             f"- Approved Appian references: {', '.join(references) or 'none'}",
             f"- Target runs: {', '.join(runs['java']) or 'none'}"]
    if not runs["appian"]:
        next_step = "Authorize an Appian run."
    elif not references:
        next_step = "Review the Appian results. Resolve failures or select a passing run for reference approval."
    elif not runs["java"]:
        next_step = "Select the approved Appian reference and authorize a target run."
    else:
        handoff = within(qa, "handoff.json")
        shipped = load(handoff) if handoff.is_file() else {}
        if shipped.get("suite") == suite and shipped.get("run") in runs["java"]:
            next_step = f"Read the [QA handoff]({handoff.as_uri()}) for run {shipped['run']}."
        else:
            next_step = "Select the target run and Appian reference to review parity evidence and prepare the handoff."
    return "\n".join([*lines, "", f"Next: {next_step}"])


def scaffold(project, qa):
    for directory in (qa, project / "qa"):
        require(directory.resolve() == directory, "Refusing a symlinked QA output directory")
        directory.mkdir(parents=True, exist_ok=True)
    files = [(path, project / "qa" / path.relative_to(ROOT / "templates/framework"))
             for path in (ROOT / "templates/framework").rglob("*") if path.is_file()]
    for src, dst in files:
        require(within(project, dst) == dst, "Refusing a symlinked scaffold destination")
        if dst.exists():
            require(dst.is_file() and (src.read_bytes() == dst.read_bytes() or
                                      dst.parts[-2:] in {("profiles", "example.json"),
                                                          ("environments", "example.json")}),
                    f"Scaffold conflict (preserved): {dst.name}")
    for src, dst in files:
        if not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            with dst.open("xb") as handle:
                with src.open("rb") as seed:
                    shutil.copyfileobj(seed, handle)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Local Appian QA artifact tooling")
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--app", required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("init", "check", "features", "suite", "handoff", "status"):
        commands.add_parser(name)
    for name in ("review", "approve"):
        cmd = commands.add_parser(name)
        cmd.add_argument("gate", choices=("scenarios", "automation", "reference"))
        cmd.add_argument("--run")
        if name == "approve":
            cmd.add_argument("--snapshot", required=True)
            cmd.add_argument("--by", required=True)
    cmd = commands.add_parser("automation")
    cmd.add_argument("--max-loops", type=int, default=3)
    cmd = commands.add_parser("sample")
    cmd.add_argument("--seed", required=True)
    cmd.add_argument("--share", type=float, default=0.05)
    cmd = commands.add_parser("results")
    cmd.add_argument("--run", required=True)
    cmd.add_argument("--system", choices=("appian", "java"), required=True)
    for name in ("fixture", "environment", "build", "suite-hash"):
        cmd.add_argument(f"--{name}", required=True)
    cmd = commands.add_parser("report")
    cmd.add_argument("--run", required=True)
    cmd.add_argument("--reference")
    cmd.add_argument("--xlsx", action="store_true")
    args = parser.parse_args(argv)
    try:
        run(args)
    except (ValueError, KeyError, TypeError, AttributeError, OSError, ImportError) as error:
        print(f"QA: {error}", file=sys.stderr)
        return 1
    return 0


def run(args):
    project = args.project.resolve()
    app = args.app
    require(re.fullmatch("[A-Z][A-Z0-9]{1,7}", app), "Invalid application code")
    directory = within(project, f"apps/{app}")
    qa = directory / "qa"
    require(qa == qa.resolve(), "Refusing a symlinked QA output directory")
    basis = release(project, app, directory)
    if args.command == "check":
        print(json.dumps({**basis, "ready": sorted(basis["ready"]), "ids": sorted(basis["ids"]),
                          "issues": sorted(basis["issues"]), "rulesPaths": sorted(basis["rulesPaths"])}))
        return
    if args.command == "init":
        scaffold(project, qa)
        return
    cat = within(qa, "scenarios.json")
    status_header = f"# QA status: {app}\n"
    if args.command == "status" and not cat.is_file():
        print(status_header + "\nNext: confirm BA has released this application and design the scenarios.")
        return
    rows = catalog(cat, app, basis)
    generated = within(qa, f"features/{app}.feature")
    approval_hash = digest(cat)
    if args.command == "features":
        require(any(row["kind"] == "contract" for row in rows), "No executable scenarios")
        write(generated, feature(app, rows))
        return
    if args.command == "sample":
        write(within(qa, "verification/sample.json"),
              {"catalogHash": approval_hash, **sample(rows, args.seed, args.share)})
        return
    sample_path = within(qa, "verification/sample.json")
    if args.command == "status" and not sample_path.is_file():
        print(status_header + "\nNext: complete independent scenario review and prepare the manual sample.")
        return
    sampled = load(sample_path)
    sample_keys = {key: sampled[key] for key in ("seed", "highConfidenceShare",
                                                  "lowConfidence", "highConfidenceSample")}
    current_sample = (sampled["catalogHash"] == approval_hash
                      and sample_keys == sample(rows, sampled["seed"], sampled["highConfidenceShare"]))
    if args.command == "status" and not current_sample:
        print(status_header + "\nThe scenarios changed. Next: repeat independent review and prepare a fresh sample.")
        return
    require(current_sample, "Missing, changed or stale manual sample")
    scenario_approval = within(qa, "verification/approval.json")
    scenario_fields = {"catalogHash": approval_hash, "sampleHash": digest(sample_path),
                       "independentReviewPassed": True, "manualSamplePassed": True}
    if args.command in {"review", "approve"} and args.gate == "scenarios":
        review_paths = [within(qa, f"verification/{name}") for name in ("review.md", "findings.json")]
        human_review(args, f"Scenario review: {app}",
                     "Confirm the independent review passed and that this manual sample is acceptable.",
                     scenario_review(rows, sampled, basis, qa), scenario_approval, scenario_fields,
                     review_hashes=[(p.name, digest(p)) for p in review_paths if p.is_file()],
                     review_file=within(qa, "verification/scenario-review.md"))
        return
    approval = load(scenario_approval) if scenario_approval.is_file() else {}
    scenarios_approved = approved(approval, scenario_fields)
    if args.command == "status" and not scenarios_approved:
        print(status_header + "\nNext: review the scenario sample and decide whether to approve.")
        return
    require(scenarios_approved, "Missing or stale QG1 approval")
    framework = within(project, "qa")
    paths = [cat, generated, framework / "package-lock.json", framework / "package.json",
             framework / "playwright.config.ts", framework / "tsconfig.json",
             framework / f"profiles/{app}.json"]
    if args.command == "status" and any(not path.is_file() for path in paths):
        print(status_header + "\nScenario review approved. Next: prepare the shared automation.")
        return
    for folder in (framework / "src", qa / "steps", qa / "fixtures"):
        paths.extend(path for path in folder.rglob("*")
                     if path.is_file() and path.suffix in {".ts", ".json", ".cjs"})
    require(generated.read_text(encoding="utf-8") == feature(app, rows), "Stale generated features")
    require(all(within(project, path) == path for path in paths), "Symlinked suite input")
    suite = fingerprint(paths, project)
    if args.command == "status":
        print(status_header + "\n" + workflow_status(qa, suite, rows))
        return
    if args.command in {"review", "approve"}:
        state = automation(qa, suite)
        if args.gate == "automation":
            path = within(qa, "automation/review.json")
            require(state["status"] in {"awaiting-approval", "approved"},
                    "Automation review is missing, stale or has unresolved findings")
            review = load(path)
            evidence = [f"Independent reviewer: {review['reviewedBy']} · Round: {review['round']}."]
            evidence += [f"- {item['id']} ({item['severity']}, {item['status']}): {item['issue']}"
                         + (f"\n  - Rechecked: {item['verification']}" if item["status"] == "fixed"
                            else f" — accepted by {item['acceptedBy']}")
                         for item in review["findings"]]
            if not review["findings"]:
                evidence.append("\nNo findings reported.")
            if review.get("limitations"):
                evidence.extend(["", "Remaining limitations:",
                                 *(f"- {item}" for item in review["limitations"])])
            human_review(args, "Automation review",
                         "Confirm the independent review is complete and the suite is ready for authorized runs.",
                         evidence, within(qa, "automation/approval.json"),
                         {"suite": suite, "reviewHash": digest(path), "reviewPassed": True})
        else:
            require(state["status"] == "approved", "Automation approval is required")
            require(args.run, "Select an Appian run for reference review with --run")
            directory = run_dir(qa, args.run)
            path = within(directory, "run-result.json")
            source = load(path)
            contracts = [row for row in rows if row["kind"] == "contract"]
            require(source["system"] == "appian" and source["suite"] == suite
                    and source["application"] == app and source["run"] == args.run
                    and set(source["results"]) == {row["id"] for row in rows}
                    and contracts and all(source["results"][row["id"]] == "PASS" for row in contracts),
                    "Choose a full passing Appian run for the current suite")
            referral = within(directory, "reconciliation-request.json")
            require(not referral.exists() or not load(referral)["cases"],
                    "The selected run has a BA reconciliation request")
            human_review(args, "Appian reference review",
                         "Confirm that no source discrepancies are pending and select this run for comparison.",
                         [f"Run: {args.run} · Environment: {source['environment']} · Build: {source['build']}"
                          f" · Fixture: {source['fixture']}.", "",
                          f"All {len(contracts)} contract scenarios passed. Investigations do not count as passes."],
                         within(directory, "reference-approval.json"),
                         {"resultHash": digest(path), "pendingDiscrepancies": False})
        return
    if args.command == "suite":
        print(suite)
        return
    if args.command == "automation":
        state = automation(qa, suite, args.max_loops)
        print(json.dumps(state))
        require(state["status"] != "escalate", "Automation review limit reached; escalate to QA")
        return
    if args.command == "handoff":
        completion = within(qa, "reports/completion-report.md")
        status = within(qa, "reports/status-report.md")
        trace = within(qa, "reports/traceability.json")
        evidence = load(trace)
        require(evidence["suite"] == suite and completion.is_file() and status.is_file(),
                "Missing or stale QA report")
        write(within(qa, "handoff.json"), {"application": app, "basis": basis["basis"],
                                         "suite": suite, "run": evidence["run"],
                                         "traceability": "reports/traceability.json",
                                         "status": "reports/status-report.md",
                                         "completion": "reports/completion-report.md"})
        return

    output = run_dir(qa, args.run)
    if args.command == "results":
        require(args.suite_hash == suite, "Runner suite has changed")
        require(automation(qa, suite)["status"] == "approved",
                "Missing or stale automation review approval")
        require(all(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,79}", alias)
                    for alias in (args.fixture, args.environment, args.build)), "Use safe run aliases")
        environments = load(within(framework, f"environments/{app}.json"))
        require(text(environments.get(args.system, {}).get("alias"))
                and environments[args.system]["alias"] == args.environment,
                "Run environment is not the approved alias for this system")
        require(not (output / "run-result.json").exists(), "Run already normalized; use a new run ID")
        write(output / "run-result.json",
              {"application": app, "run": args.run, "suite": suite, "system": args.system,
               "fixture": args.fixture, "environment": args.environment, "build": args.build,
               "results": runner_results(load(output / "playwright.json"), rows)})
        return
    result = load(output / "run-result.json")
    require(result["suite"] == suite, "Results no longer match suite")
    analysis_path = output / "analysis.json"
    analysis = load(analysis_path) if analysis_path.exists() else {}
    reports(qa, output, result, rows, basis, analysis, run_dir(qa, args.reference) if args.reference else None,
            framework / f"profiles/{app}.json", args.xlsx)


def reports(qa, output, result, rows, basis, analysis, reference, profile, xlsx):
    statuses = result["results"]
    require(set(statuses) == {row["id"] for row in rows} and set(statuses.values()) <= STATUSES,
            "Invalid run results")
    reviews = analysis.get("cases", {})
    contracts = {row["id"] for row in rows if row["kind"] == "contract"}
    disputed = []
    for row in rows:
        sid = row["id"]
        review = reviews.get(sid, {})
        if (result["system"] == "appian" and statuses[sid] == "FAIL"
                and review.get("kind") == "story-discrepancy"):
            fields = ("reviewedBy", "expected", "observed", "evidence")
            require(all(text(review.get(key)) for key in fields), f"{sid}: incomplete discrepancy review")
            disputed.append({**{key: row[key] for key in ("id", "storyIds", "inventoryIds", "knownIssueIds")},
                             **{key: review[key] for key in fields}})
    if disputed or (output / "reconciliation-request.json").exists():
        write(output / "reconciliation-request.json", {"owner": "BA", "run": result["run"],
                                                        "cases": disputed})
    comparison = {}
    if reference:
        source = load(reference / "run-result.json")
        review = load(reference / "reference-approval.json")
        require(review["resultHash"] == digest(reference / "run-result.json")
                and text(review["approvedBy"]), "Missing or stale reference approval")
        source["pendingDiscrepancies"] = review["pendingDiscrepancies"]
        require(result.get("run") != source.get("run"), "Same source and target run")
        comparison = compare(source, result, contracts, reviews,
                             load(profile).get("platformDifferences", {}))
    parity = "Target comparison: not performed.\n"
    if reference:
        counts = ", ".join(f"{label}: {sum(verdict == label for verdict in comparison.values())}"
                           for label in ("Match", "Platform difference", "Migration defect", "Unresolved"))
        parity = f"Target comparison against Appian reference **{source['run']}**: {counts}.\n"
    lines = [f"# {result['system']} execution: {result['run']}", "",
             f"Build: {result['build']} | Environment: {result['environment']} | Fixture: {result['fixture']}",
             "", parity, "| Scenario | Runtime | Comparison |", "| --- | --- | --- |"]
    for row in rows:
        sid = row["id"]
        title = row["title"].replace("|", r"\|")
        lines.append(f"| {sid}: {title} | {statuses[sid]} | {comparison.get(sid, '-')} |")
    write(output / "execution-report.md", "\n".join(lines) + "\n")
    scenario_links = [{**{key: row[key] for key in ("id", "storyIds", "inventoryIds", "knownIssueIds")},
                       "status": statuses[row["id"]], "comparison": comparison.get(row["id"])}
                      for row in rows]
    links_by_id = {key: [] for key in sorted(basis["ids"])}
    for row in scenario_links:
        for key in row["inventoryIds"]:
            links_by_id[key].append(row)
    coverage = {key: sorted({item for row in scenario_links if predicate(row)
                             for item in row["inventoryIds"]} & basis["rulesPaths"])
                for key, predicate in (("designed", lambda row: True),
                                       ("passed", lambda row: row["status"] == "PASS"))}
    coverage["denominator"] = sorted(basis["rulesPaths"])
    covered_stories = {story for row in rows if row["kind"] == "contract" for story in row["storyIds"]}
    uncovered_stories = sorted(basis["ready"] - covered_stories)
    trace = within(qa, "reports/traceability.json")
    write(trace, {"run": result["run"], "system": result["system"], "suite": result["suite"],
                  "inventory": links_by_id,
                  "draftStories": basis["draft"], "uncoveredReadyStories": uncovered_stories,
                  "rulePathCoverage": coverage})
    if xlsx:
        from openpyxl import Workbook
        workbook = Workbook()
        sheet = workbook.active
        sheet.append(["Inventory", "Scenario", "Story IDs", "Runtime", "Comparison"])
        for key, links in links_by_id.items():
            if not links:
                sheet.append([key])
            for item in links:
                sheet.append([key, item["id"], ", ".join(item["storyIds"]),
                              item["status"], item["comparison"]])
        workbook.save(within(qa, "reports/traceability.xlsx"))
    total = len(coverage["denominator"])
    metrics = ", ".join(f"{key} {len(coverage[key])}/{total}"
                        + (f" ({len(coverage[key]) / total:.1%})" if total else " (N/A)")
                        for key in ("designed", "passed"))
    summary = (f"Latest run: **{result['run']}** ({result['system']}). Contract passes: "
               f"{sum(statuses[sid] == 'PASS' for sid in contracts)}/{len(contracts)}. "
               f"Rule/path coverage (all inventory rules/transitions): {metrics}. "
               f"Investigations: {len(rows) - len(contracts)}. Draft stories: {len(basis['draft'])}. "
               f"Ready stories without a contract scenario: {len(uncovered_stories)}. "
               f"BA referrals in this run: {len(disputed)}.\n")
    write(within(qa, "reports/status-report.md"), "# QA status\n\n" + summary)
    write(within(qa, "reports/completion-report.md"),
          "# QA completion evidence (not acceptance)\n\n" + summary +
          "\n" + parity +
          "\nSee traceability.json and the run's execution report for evidence and coverage gaps.\n")


if __name__ == "__main__":
    sys.exit(main())
