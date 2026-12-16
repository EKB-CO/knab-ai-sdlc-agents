# Run sequence: Inventory, then User Stories, then RVA

Status: V3.0, not yet run on real data. Contract: `docs/V3-CONTRACT.md` section 8. Machine-readable twin: `docs/run-sequence.json` (same steps, same paths).

The order the user asked for is **Inventory Agent, Story Writer, Requirements Verification Agent (RVA)**. One step sits between the first two: the **project-level Phase G** of the Inventory Coordinator (registry import, grouping, workbooks, Portfolio Index). It must run before stories, because **stories cite only imported `KI-` codes**.

```
S0 project init (human)
 |
S1 Inventory, one run per application (parallel allowed)
 |   wait until every application in scope is done
S2 Phase G, once per project: import, grouping, registry workbook, Portfolio Index
 |
S3 Story Writer, one run per application (parallel allowed)
 |
S4 RVA, one run per application (parallel allowed)
 |
S5 RVA cross-application pass, once (only when more than one application is in scope)
 |
S6 gate: no High finding and no blocked unit?  --no-->  loop (max limits.maxVerificationLoops, default 3)
 |yes
S7 manual quality sample (BA)
 |
S8 release to QA
```

## Conventions

- **Working directory** for every command: the V3 root (the folder holding this file). `<PROJECT>` is the project folder (section "How to start"); it is **outside** V3 and holds the run output. Commands are written with `<PROJECT>` and `<APP>` placeholders.
- **Python:** scripts that need `openpyxl` or `XlsxWriter` run as `python -E tools/<script>`; they live in the user site-packages, which `python -I` hides. Every other script runs as `python -I tools/<script>`. The Excel scripts are `inventory_to_xlsx.py`, `ki_to_xlsx.py`, `portfolio_to_xlsx.py`, `build_stack_matrix.py` and `tools/v3_selftest.py`.
- **Exit codes** of every script: 0 ok, 1 findings that fail, 2 usage. A step is not `done` on exit 1.
- **State and resume.** Every agent run starts with the resume protocol (`agents/shared/run-state-and-logging.md`). The tool is `tools/ba_state.py`:

| Need | Command |
|---|---|
| Start a run (takes `run.lock`, creates or resumes `state.json`) | `python -I tools/ba_state.py init --dir <dir> --agent <agent> [--app <APP>] [--mode full\|change]` |
| Write the plan (units) once, before executing | `python -I tools/ba_state.py plan --dir <dir> --units <units.json>` |
| Mark a unit | `python -I tools/ba_state.py unit --dir <dir> --id <unit> --status in_progress\|done\|failed\|blocked [--output <path>]` |
| After a crash or at every start | `python -I tools/ba_state.py reconcile --dir <dir>` then `progress --dir <dir>` |
| Record a decision | `python -I tools/ba_state.py decision --dir <dir> --what "<text>" --why "<text>"` |
| Take over a stale lock (30 minutes) | `python -I tools/ba_state.py init --dir <dir> --agent <agent> --takeover` |

  State directories: `<PROJECT>/apps/<APP>/work` (inventory), `<PROJECT>/registry` (project level), `<PROJECT>/apps/<APP>/stories`, `<PROJECT>/apps/<APP>/verification`.
- **Lock inheritance.** `ba_state.py init` takes `run.lock` and prints a JSON with the `runId` of the run. A script started inside that run must carry the same id, or it is refused by the lock its own run holds: set the environment variable `BA_RUN_ID=<runId>` for the whole step (PowerShell: `$env:BA_RUN_ID = '<runId>'`) or pass `--run-id <runId>` to `ki_import.py`, `ki_groups.py` (`add`, `add-member`, `close`) and `portfolio_build.py`. These scripts re-enter the lock of their own run and leave it held; the step owner releases it at the end with `ba_state.py unlock --dir <dir>`. A lock held by another run id is always refused (wait, or `--takeover` after 30 minutes with the user's confirmation).
- **Project helper** `tools/ba_project.py`: `init` (writes `project.json`, makes the folders), `check` (the S0 gate), `handoff` (writes the four inventory keys of `handoff.json`, G6), `loop` (the verification loop counter), `fresh` (is the inventory the one the registry import saw).
- **If a script is missing or fails to start:** the agent file names a by-hand fallback (listed per step below). Use it, and write "done by hand" in the report and the run log. Never skip a step silently.
- **Atomic outputs:** write `<name>.tmp`, validate, rename. A half-written file never has its final name.

---

## S0. Project init (human or coordinator)

| | |
|---|---|
| Agent | none (a person, or the coordinator on request) |
| Must find first | the export folder of each application (`app/application/*.xml`, `app/META-INF/export.log`) and/or MCP access; an `appCode` per application matching `^[A-Z][A-Z0-9]{1,7}$` |
| Does | creates `<PROJECT>/` with `apps/<APP>/{work,inventory,stories,verification}` and `registry/`; writes `<PROJECT>/project.json` (`docs/V3-CONTRACT.md` section 2.9) |
| Produces | `<PROJECT>/project.json` |
| Gate | `ba_project.py check` exit 0: every `appCode` unique and valid; every source path exists; each application has an export path or an MCP site |
| Stop | an invalid or duplicate `appCode`; no source for an application |

```
python -I tools/ba_project.py init --project <PROJECT> --name <NAME> --app <APP>[:<Display name>] [--app ...] [--export <APP>=<export root>] [--mcp <APP>=<site url>] [--out-of-package <APP>=<path>] [--max-loops 3]
python -I tools/ba_project.py check --project <PROJECT>
```

By hand (no script): write `project.json` from the shape in `docs/V3-CONTRACT.md` section 2.9 and make the folders; say "done by hand".

---

## S1. Inventory Agent (one run per application; applications may run in parallel)

| | |
|---|---|
| Agent file | `agents/appian-inventory/appian-inventory-coordinator.agent.md` (phases 0, A to F). Single-agent variant: `agents/appian-inventory/appian-inventory.agent.md`. **Size rule:** up to 100 objects and up to 5 batches, single agent; above 100 objects or above 5 batches, Coordinator with subagents. |
| Subagents it spawns | `agents/appian-inventory/appian-inventory-analyzer.agent.md`, `agents/appian-inventory/appian-inventory-data.agent.md`, `agents/appian-inventory/appian-inventory-security.agent.md`, and the second reader `agents/appian-inventory/appian-inventory-reviewer.agent.md` (after every batch, the cross-cutting passes and the application) |
| Must find first | `<PROJECT>/project.json`; the application's export folder and/or MCP site; `<PROJECT>/apps/<APP>/work/` |
| State dir | `<PROJECT>/apps/<APP>/work` |
| Produces | `apps/<APP>/work/` (`parsed.json`, `detect.json`, `briefs.json`, `pass*.json`, `sourceManifest.json`, `derive-report.json`, `quality-gate.json`, `run.json`, `reads-<batchId>.json`, `review/review-*.json`, state files); `apps/<APP>/inventory/inventory.json`, `inventory.xlsx`, `evidence-check.json` |
| Gate | `inv_validate.py` exit 0 (`work/quality-gate.json` has `passed: true`); evidence check reports no ERROR; every batch, the cross-cutting passes and the application reviewed by the Inventory Reviewer with no open finding (the application review replaces the self-check). Group quality (IV9) runs in S2 |
| Stop | validator exit 1 after the agent fixed what it can; export missing or unreadable; lock held by another run |

Commands in order (the agent runs them; shown here so a run can be reproduced by hand). `<work>` = `<PROJECT>/apps/<APP>/work`, `<inv>` = `<PROJECT>/apps/<APP>/inventory`.

```
python -I tools/ba_state.py init --dir <work> --agent inventory --app <APP> --mode full
python -I tools/inv_source_detect.py --dir <export root> [--site <url>] --json
python -I tools/ba_state.py log --dir <work> --unit capture --event start --message "<sourceType> at <path>"
python -I tools/inv_parse.py <export app> <work>/parsed_export.json --app-code <APP> --manifest-out <work>/sourceManifest.export.json
   (MCP source: mcp_plan.py, mcp_fetch.py, inv_mcp_reduce.py, inv_mcp_normalize.py <mcp dir> <work>/parsed_mcp.json --app-code <APP> --manifest-out <work>/sourceManifest.mcp.json)
python -I tools/inv_merge_sources.py <work>/parsed_export.json <work>/parsed_mcp.json <work>/parsed.json     (both sources only; writes <work>/sourceManifest.json)
python -I tools/inv_detect.py <work>/parsed.json <work>/detect.json [--export <export app>]
python -I tools/inv_brief.py <work>/parsed.json <work>/detect.json <work>/briefs.json [--export <export app>]
python -I tools/inv_candidates.py <export app> <work>
python -I tools/inv_merge.py --skeleton <work>/parsed.json --out <work>/pass1-skeleton.json
   ... batch planning, dossiers (inv_dossier*.py), subagent passes, inv_check_pass.py after each pass file, inv_assemble.py, cross-cutting passes, inv_check_cross.py ...
python -I tools/inv_merge.py --work <work> --out <inv>/inventory.json --parsed <work>/parsed.json
python -I tools/inv_subtypes.py <inv>/inventory.json
python -I tools/inv_derive.py <inv>/inventory.json <work>
python -I tools/inv_validate.py <inv>/inventory.json --write-gate --work <work>
python -I tools/inv_evidence_check.py <inv>/inventory.json <work>/sourceManifest.json --json <inv>/evidence-check.json
python -E tools/inventory_to_xlsx.py <inv>/inventory.json <inv>/inventory.xlsx
python -I tools/ba_state.py log --dir <work> --unit run --event done --counts "<final counts>"
```

Single-export shortcut: `python -I tools/inv_capture.py --source export --dir <export root> --work <work> --app-code <APP>` runs the capture phase in one call.

**Two export folders.** `<export root>` is the extracted export folder that **contains `app/`** (`inv_source_detect.py` and `inv_capture.py --dir` take it). `<export app>` is `<export root>/app` (the folder holding `application/`, `group/`, `META-INF/`...); `inv_parse.py`, `inv_detect.py`, `inv_brief.py` and `inv_candidates.py` take that one. In `project.json` `sources.export` is the export root.

Fallbacks: no script, no step. If `ba_state.py` is missing, keep `progress.md` by hand as the old protocol did and say so; the pass checks (`inv_check_pass.py`) and the validator have no fallback: without the validator the gate is **not passed**.

The inventory carries **no assessment** (memo: "assessment logic will be added after human review; inform the user when you are running without this logic"). Temporary issue ids (`Q-`, `LD-`, `R-`) only; the registry allocates `KI-`, `RK-`.

---

## S2. Phase G: project-level steps (once, after every application in S1 is `done`)

| | |
|---|---|
| Agent file | `agents/appian-inventory/appian-inventory-coordinator.agent.md`, section "Phase G" (the Inventory Coordinator; there is no separate agent) |
| Must find first | for every application in scope: `apps/<APP>/inventory/inventory.json` and `apps/<APP>/work/quality-gate.json` with `passed: true` (`ki_import.py` refuses an application without a passed gate; `--force-gate` overrides and is recorded). An application that failed S1 stays out and is named in the report |
| State dir and lock | `<PROJECT>/registry` (`registry/run.lock`, one writer) |
| Produces | `registry/known-issues.json`, `known-issues.xlsx`, `import-report.json`, `group-candidates.json`, `portfolio-index.json`, `portfolio-index.xlsx`, `portfolio-links.json`, `portfolio-ids.json`; per application `apps/<APP>/inventory/issue-map.json` |
| Gate | import exit 0; every similarity candidate is a confirmed group or a logged rejection; `ki_groups.py check` exit 0; both workbooks written; a second `ki_import.py` run allocates 0 codes |
| Stop | import refuses an inventory that contains a `KI-`, `GR-` or `RK-` code, two folders with one `appCode`, an `appCode` that `project.json` does not list, a missing or failed quality gate, or a run that would close more than 30% of an application's open issues (`--force-close` after the BA has looked); group check exit 1; registry lock held by another run |

```
python -I tools/ba_state.py init --dir <PROJECT>/registry --agent inventory-project      # prints {"runId": "RUN-..."}; takes <PROJECT>/registry/run.lock
set BA_RUN_ID=<runId>      (PowerShell: $env:BA_RUN_ID = '<runId>')                       # every command below inherits the run; or add --run-id <runId> to each
python -I tools/ki_import.py --project <PROJECT> [--apps A,B] [--dry-run]                                  # G1 allocate KI-/RK- codes, write issue-map.json (inventoryHash, changedCodes)
python -I tools/ki_similarity.py --registry <PROJECT>/registry/known-issues.json --threshold 0.80 --out <PROJECT>/registry/group-candidates.json   # G2 proposals only
python -I tools/ki_groups.py add --registry <PROJECT>/registry/known-issues.json --type SIM --members KI-001,KI-002 --reasoning "<text>" --confirmed-by "<name>"
        (directed: --type BLK --members KI-001:blocker,KI-002:blocked ; CAU: cause / effect ; LNK: no roles)
python -I tools/ki_groups.py check --registry <PROJECT>/registry/known-issues.json                           # G3
python -I tools/ki_groups.py effective-blockers --registry <PROJECT>/registry/known-issues.json
python -I tools/portfolio_build.py --project <PROJECT> --out <PROJECT>/registry                           # G4 Portfolio Index (writes portfolio-links.json)
python -E tools/portfolio_to_xlsx.py <PROJECT>/registry/portfolio-index.json <PROJECT>/registry/portfolio-index.xlsx
python -E tools/ki_to_xlsx.py <PROJECT>/registry/known-issues.json <PROJECT>/registry/known-issues.xlsx --portfolio-links <PROJECT>/registry/portfolio-links.json   # G5 after G4
python -I tools/ba_project.py handoff --project <PROJECT> [--app A,B]                                          # G6 the four handoff keys of every application (atomic; other keys untouched)
python -I tools/ba_state.py unit --dir <PROJECT>/registry --id handoff:<APP> --status done                     # per application
python -I tools/ba_state.py unlock --dir <PROJECT>/registry                                                    # the owner of the run releases the lock
```

Order: G4 builds the Portfolio Index first because the registry workbook (G5) has a `Portfolio links` column that reads `portfolio-links.json`, which `portfolio_build.py` writes. The agent file uses the same numbering.

Fallbacks (named in `agents/shared/known-issue-handling.md`): `ki_import.py` missing: section 9 by-hand allocation and `issue-map.json`, "imported by hand" in the report; `ki_similarity.py` missing: compare descriptions by reading; `ki_groups.py` missing: edit the `groups` array by hand and apply the checks of section 8 by reading; workbooks missing: section 11 spec, state "workbook not generated". The Portfolio Index (section 10) may be built by reading the inventories and marked "built by hand".

G6 (last step of S2): the Inventory Coordinator runs `ba_project.py handoff`, which writes the `inventory` (with its sha256 and counts), `sourceManifest`, `registry` and `portfolioIndex` keys of `apps/<APP>/handoff.json` once per application (shape: `docs/V3-CONTRACT.md` section 2.6), atomically, and refuses to write anything when an input file is missing. The Coordinator is the only writer of these four keys. The Story Writer adds `stories`, the Verification Coordinator adds `verification`. By hand (script missing): write the same four keys with the hashes from `ba_state.py hash <file>` and say "handoff written by hand".

**What the import records for the next steps.** `registry/import-report.json` and `apps/<APP>/inventory/issue-map.json` carry the `inventoryHash` (sha256 of `inventory.json` at import) and `changedCodes` `{added, updated, closed, reopened, groupsChanged}` (KI and GR codes). The registry's `importLog` keeps them per run, so a Story Writer that was absent for several imports can take the union since its own last `importRun`. `owner`, `status`, `blocker`, `resolution` and `approval` belong to the registry from the first import on; the import never overwrites them.

Human decisions in S2: confirm or reject each group candidate and each name-only Portfolio Index match (`registry/portfolio-confirmations.json`); set `owner` and other registry-owned fields.

---

## S3. Story Writer (one run per application; applications may run in parallel)

| | |
|---|---|
| Agent file | `agents/user-stories/us-coordinator.agent.md`; subagents `us-behavior.agent.md`, `us-data.agent.md`, `us-integration.agent.md`; prompts `user-story-prompts.md` |
| Must find first | `apps/<APP>/inventory/inventory.json`; `apps/<APP>/inventory/issue-map.json`; `registry/known-issues.json`; `python -I tools/ba_project.py fresh --project <PROJECT> --app <APP>` exits 0 (the inventory hash recorded by the last registry import equals the hash of `inventory.json` now). If not: stop with "registry import needed" and go back to S2 |
| State dir | `<PROJECT>/apps/<APP>/stories` |
| Produces | `stories/<APP>-stories-capability.md`, `-behavior.md`, `-data.md`, `-integration.md`, `<APP>-coverage-report.md`, `<APP>-backlog.md`, `<APP>-open-questions.md`, `<APP>-legacy-defects.md`, `index.json`, `trace-index.json`, `plan.json`, state files; the `stories` key of `apps/<APP>/handoff.json` |
| Gate | Pass 4 mechanical self-check: counts, ids resolve, brackets present, sizes S or M, technology-term scan; every object cited in a story or listed in the "Technical and shared objects" appendix with a reason code. The writer gives no verdict on meaning |
| Stop | issue map or registry missing or stale; inventory changed during the run (units become stale, rerun them) |

```
python -I tools/ba_project.py fresh --project <PROJECT> --app <APP>                                   # precondition: exit 0
python -I tools/ba_state.py init --dir <PROJECT>/apps/<APP>/stories --agent story-writer --app <APP>
python -I tools/ki_groups.py effective-blockers --registry <PROJECT>/registry/known-issues.json      # which stories stay in draft
python -I tools/ba_state.py unit --dir <PROJECT>/apps/<APP>/stories --id <unit> --status done --output <path>
```

Fallback: without `ba_state.py` keep the ledger by hand as `state.json`; without `ki_groups.py effective-blockers`, derive the blocker from the registry by reading (own `blocker: Yes`, or blocked by an open issue through a `GR-BLK` group).

---

## S4. RVA: Requirements Verification (one run per application)

| | |
|---|---|
| Agent file | `agents/verification/verification-coordinator.agent.md`; subagents `inventory-verifier.agent.md`, `story-structure-verifier.agent.md`, `correctness-verifier.agent.md`, `consistency-verifier.agent.md`; stack plug-in `agents/verification/stacks/appian/` |
| Must find first | `apps/<APP>/handoff.json` with `inventory` and `stories` keys; `work/sourceManifest.json` and the raw source files it names; `registry/known-issues.json`; `ba_project.py fresh --project <PROJECT> --app <APP>` exit 0 (the registry import saw the inventory whose hash the handoff holds); `agents/verification/stacks/appian/coverage-matrix.json` |
| State dir | `<PROJECT>/apps/<APP>/verification` |
| Produces | `verification/<APP>-verification-report.md`, `verification/findings.json`, `verification/results/*.json`, `verification/sample.json`, state files; copy of the routed findings to `apps/<APP>/findings.json`; the `verification` key of `handoff.json` |
| Gate | no High finding and no blocked unit (`handoff.json` `verification.passed: true`). Medium findings are listed and do not fail the gate unless the BA says so |
| Stop | a path of the handoff is missing (High finding, dependent checks `blocked`); the registry import is stale |

```
python -I tools/ba_state.py init --dir <PROJECT>/apps/<APP>/verification --agent verification --app <APP>
python -I tools/inv_validate.py <PROJECT>/apps/<APP>/inventory/inventory.json --work <PROJECT>/apps/<APP>/work       # IV11 (exit code recorded)
python -I tools/ki_groups.py check --registry <PROJECT>/registry/known-issues.json
python -I tools/inv_evidence_check.py <PROJECT>/apps/<APP>/inventory/inventory.json <PROJECT>/apps/<APP>/work/sourceManifest.json
```

Stack matrix, when `coverage-matrix.json` must be regenerated: `python -E tools/build_stack_matrix.py docs/story-coverage-matrices.xlsx agents/verification/stacks/appian/coverage-matrix.json`. Fallback if the script fails: keep the committed JSON and state its date in the report.

## S5. RVA cross-application pass (once; only when more than one application is in scope)

| | |
|---|---|
| Agent file | `agents/verification/cross-application-verifier.agent.md`, started by the coordinator (Pass 3) |
| Must find first | S4 finished for all applications; `registry/portfolio-index.json` and `registry/portfolio-links.json` (built in S2); all inventories |
| Produces | portfolio findings (including proposals for cross-application groups, routed to the BA), merged by the coordinator into each application's `findings.json` (Pass 4 again) |
| Gate | same as S4, over all applications |
| Stop | "Portfolio Index missing" (High, routed to the Inventory Coordinator) |

The verifier only **verifies** the Portfolio Index. It never builds it and never copies a value from one inventory into another.

---

## S6. Gate and loop

```
gate = every application: verification.passed == true  AND  portfolio findings: no High
```

If the gate fails (`limits.maxVerificationLoops` of `project.json`, default 3):

1. **Start the loop:** `python -I tools/ba_project.py loop --project <PROJECT> --app <APP>` (increments `apps/<APP>/verification/loop.json`; **exit 1 when `limits.maxVerificationLoops` is already used: stop and hand the open findings to the BA**), then record it: `python -I tools/ba_state.py decision --dir <PROJECT>/registry --what "verification loop N" --why "<findings summary>"`. After the BA decides to continue: `ba_project.py loop --project <PROJECT> --app <APP> --reset --reason "<decision>"`.
2. **Inventory-routed findings** (`routeTo: inventory` or `both`): the Inventory Coordinator runs in **change mode** (`agents/appian-inventory/appian-inventory-coordinator.agent.md`, "Change mode", `agents/shared/change-mode.md` section 2): writes `changePlan.json` first, patch-merges, proves every record outside the plan is hash-identical, writes `changeset.json`. Then **S2 again for the changed applications only** (`ki_import.py --apps <APP>`; it closes, never deletes).
3. **Story-routed findings** (`story-writer` or `both`): the Story Writer in change mode (`us-coordinator.agent.md`, "Change mode"; `change-mode.md` section 3) reads `findings.json` and `changeset.json`, computes the dirty set, patches, regenerates, splits or merges only those stories, and leaves every other story hash-identical.
4. **S4 again** in full on the dirty set and on every story that rests on a changed record or source file (computed by the verifier), the mechanical checks on every story, the aggregate checks, and a regression sample of stories where nothing changed (`change-mode.md` section 4); **S5 again** if the portfolio findings changed.
5. `routeTo: ba` findings wait for a human answer (`change-mode.md` section 5): the BA turns it into a registry update and, where needed, a finding.
6. After the last allowed loop with the gate still failed: **stop and hand the open findings to the BA**. `ba_project.py loop` refuses to start another one; only a recorded `--reset` with a reason lets the run continue.

## S7. Manual quality sample (BA)

Input: `apps/<APP>/verification/sample.json` (priority group first: stories citing effective blockers and low-quality Known Issues; then low-confidence stories; then a stratified 5% of high-confidence stories, seed recorded). The BA reviews, records decisions in the registry (status, resolution, approval) and, where a story is wrong, adds a finding with `raisedBy: BA` and returns to S6 for the affected application. The confidence rule is a **stand-in** (plan question 16).

## S8. Release to QA

Release when: the S6 gate passed for all applications; the BA closed S7; `registry/known-issues.xlsx` and `registry/portfolio-index.xlsx` are current (generated after the last import). Release set: verified stories (`apps/<APP>/stories/`), inventories (`inventory.json`, `inventory.xlsx`), the registry (`known-issues.json` and `.xlsx`, including the Risk Register sheet), the Portfolio Index. Stories that cite an open effective blocker are released as **draft**, not ready.

For migration QA, give the S8 confirmation and project path to
`appian-qa-design-coordinator` (`appian-qa-testing` skill). QA reads the BA
handoff and returns any source discrepancies as a separate referral; BA owns
reconciliation and subsequent release updates.

---

## How to start a run

### Inputs you provide

- the **export** of each application (extracted folder with `app/application/*.xml` and `app/META-INF/export.log`) and/or **MCP access** (site URL and credentials in the MCP server; read-only calls only);
- an **`appCode`** per application, pattern `^[A-Z][A-Z0-9]{1,7}$`, unique in the project (it becomes `<APP>` in ids and file names);
- optionally the **out-of-package** files an application depends on (listed in `project.json` `sources.outOfPackage`);
- who the **owners** are for Known Issues if the defaults are wrong (BusinessOwner, Architect, AppianSME, Security, BA, Ops).

### One application (`APPA`)

```
mkdir <PROJECT>\apps\APPA\work <PROJECT>\apps\APPA\inventory <PROJECT>\registry
(write <PROJECT>/project.json with applications: [{appCode: APPA, folder: apps/APPA, sources: {export: "<export root>"}}])
S1  run agents/appian-inventory/appian-inventory-coordinator.agent.md   (it executes the commands of S1)
S2  same agent, Phase G                                   (registry import, groups, workbooks, Portfolio Index)
S3  run agents/user-stories/us-coordinator.agent.md
S4  run agents/verification/verification-coordinator.agent.md
S6  if verification.passed is false: loop; else S7 and S8
```

### Two applications (`APPA`, `APPB`)

```
S1  run the Inventory Coordinator for APPA and for APPB (in parallel; each has its own work/ and lock)
    wait until both quality gates passed
S2  run Phase G ONCE for the project (never in parallel; registry/run.lock)
    -> python -I tools/ki_import.py --project <PROJECT>   (both applications)
    -> groups across applications are allowed (a GR-SIM group may contain issues of both)
S3  run the Story Writer for APPA and for APPB (in parallel)
S4  run the Verification Coordinator for APPA and for APPB (in parallel)
S5  run the cross-application pass once (Pass 3 of the coordinator)
S6  gate over both applications; loop as above
```

### What a human decides

- which applications and sources are in scope; the `appCode`s;
- each **group candidate** (confirm or reject, with reasoning) and each **name-only match** in the Portfolio Index;
- Known Issue **status, owner, resolution and approval** (a Defect Candidate becomes a Legacy Defect only on the BusinessOwner's approval, recorded with name and date);
- answers to Open Questions (SME, owner), which flow back as findings;
- the **manual sample** (S7) and the **release** (S8);
- after `maxVerificationLoops`: what to do with the findings that remain;
- the open points in `docs/V3-open-points.md` (Excel version for `FILTER`, story-confidence definition, capabilities, and the others).

### What the agents will tell you

Every inventory run starts with the memo that assessment logic is on hold. Reports state the confidence stand-in rule, scripts replaced by hand, checks that ran by reading, and units blocked.
