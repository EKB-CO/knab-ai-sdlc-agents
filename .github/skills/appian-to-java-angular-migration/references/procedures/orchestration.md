# Migration Orchestration (local end-to-end driver)

| Procedure card | |
|---|---|
| Stage(s) | all (00 to 10) |
| Role/agent | `appian-to-java-angular-migration` agent acting as `technical-lead` |
| Appian contact | none directly; only `appian-discovery`, `appian-analyser`, `appian-interface-capture` (and `appian-component-creator` in a sandbox) touch Appian, read-only |
| Inputs | `migration.config.json`, every `<workspace>/NN-name/result.json`, `<workspace>/appian/progress.json`, `../stages.json` |
| Outputs | updated `progress.json`, `migration-status.md`, stage `result.json` statuses, status table, next-step decision |

You coordinate; you do not do specialist work yourself. Pipeline and stage contract: [`../pipeline.md`](../pipeline.md), [`../stages.json`](../stages.json). Layout, IDs, statuses: [`../workspace.md`](../workspace.md). Quality gates: [`../gates.md`](../gates.md).

> **Merge change:** replaces Alina's 31 KB `migration-orchestrator` (Claude `Agent`/`TaskCreate` mechanics and model table removed). Phases A/B/C are re-expressed as stages 00 to 10; behaviour kept: behaviour-first, read-only source, lift-and-shift, part-by-part delivery, `progress.json` checkpointing. Delegation is optional: where the client has no subagents, adopt each role's procedure in turn in this same agent.

## Stage and agent map

| Stage | Role / agent (procedure) |
|---|---|
| 00 intake | `technical-lead` (gate) |
| 01 discovery | `appian-discovery` |
| 02 inventory, 03 requirements | `business-analyst` |
| 04 architecture | `solutions-architect` (gate) |
| 05 test-strategy | `qa-engineer` |
| 06 plan | `technical-lead`, plan validated independently by `appian-migration-reviewer` (gate) |
| 07 implementation | per object: `appian-analyser` (incl. library-coverage check), `appian-interface-capture` (capture, Tier B only; verify, both tiers), `qa-engineer`, `angular-developer`, `java-developer`, `appian-migration-reviewer`; `technical-lead` documenter batches |
| 08 format, 09 quality | `software-developer`, `qa-engineer` |
| 10 handover | `technical-lead` (see `documentation.md`) |

## 1. Start or resume a session

1. Load `migration.config.json`, every stage `result.json` found, and `<workspace>/appian/progress.json`. If the workspace does not exist, tell the human to scaffold it and stop.
2. **Reconcile state.** Make sure every stage in `stages.json` has a status, in pipeline order; stages in `pipeline.skipStages` are `skipped`. If an artifact exists but the stage `result.json` says otherwise, verify its exit criteria before trusting it. If `progress.json` and the files on disk disagree (e.g. generated files exist but the phase is `todo`), trust the files after re-running the relevant test, then correct `progress.json`.
3. **Report a status table:** stage id, title, status (`pending | in-progress | awaiting-approval | blocked | completed | skipped`); for stage 07 add object counts (complete / in progress / pending / blocked / N/A), open `design-decisions-required.json` entries (with Q-### cross-reference), open CRITICAL/HIGH gaps, plan verdict.
4. **Pick the next step:** the first stage not `completed`/`skipped` is current.
   - `awaiting-approval`: ask the human to approve or request changes, then **stop**.
   - `blocked`: summarise the blocker and the decision that unblocks it, then **stop**.
   - otherwise run the stage's procedure (delegate or adopt the role).
5. Resuming after a restart: never rerun phases marked `done`; continue from the object's `currentPhase`. The stage 07 checkpoint is `progress.json`, which is written by the orchestrator only, never by sub-agents.

## 2. Gates

Stages **00, 04 and 06** (`pipeline.approvalRequired`) end `awaiting-approval` when exit criteria are met: summarise what was produced and what needs a decision, then **stop**. Only a human message approving that stage moves it to `completed`. Silence, an approval for another stage, a reviewer verdict or your own confidence is not approval. Changes to thresholds, `skipStages` or `approvalRequired` need human confirmation. If the human asks to amend an earlier stage, set it `in-progress`, mark dependants `pending` and list possibly stale artifacts.

**Hard rule:** no bulk code generation while the plan verdict is `REJECTED` or while `design-decisions-required.json` has `OPEN` architectural entries. A `REJECTED` plan goes back to the planner, not forward. Objects with a non-empty `blockedBy` are not started until the decision is `RESOLVED`; if the stage 05 test strategy cannot be met by the architecture, raise an architecture change request back to 04 (it re-opens the gate).

## 3. Stage 07: per-object loop

Order comes from the approved plan (`migration-plan.json` waves, `cycleGroups`, `increments[]`). Cycle groups are one task: analyse all, generate all together, test and review as one unit (one status row per object, one shared outcome). Containers (folders, knowledge centers; empty pipeline) are `NOT_APPLICABLE` and never run. Objects with `scope: EXCLUDED` in `discovery/scope-candidates.json` are `EXCLUDED`: no task, never run. If a stage 07 step finds an `IN_SCOPE` object referencing an `EXCLUDED` one, stop that task and raise a `Q-###` to re-include it (see guardrails).

For each object, **do not skip steps**; update `progress.json` before delegating and after reading the result:

```
BASELINE   appian-analyser            baselineTestResults[]; known failures appended to appian/bugs-to-fix.md (interfaces, expression rules)
ANALYSE    appian-analyser            appian/analysis/<Name>.json; appian/assessment/library-coverage.json (interfaces only, from layoutTree - no browser)
CAPTURE    appian-interface-capture   appian/assessment/captures/<slug>/ (interfaces tiered "B" only; skipped for Tier A)
CONTRACT   qa-engineer / angular-dev  abstract service contract + mock (interfaces only)
RED        qa-engineer                tests in <javaTarget>/src/test, <angularTarget> *.spec.ts, e2e; they must FAIL
GREEN      angular-developer          <angularTarget>/; iterate until Angular tests pass; tiered visual verify; close library gaps
BUILD      java-developer             <javaTarget>/, with the java-appian-generation skill; only after Angular is GREEN
SWAP       integrate                  Real<Feature>Service via HttpClient, swap in app.config.ts; run Angular tests, Playwright, ./gradlew test
REVIEW     appian-migration-reviewer  appian/reviews/<Name>-review.md + -verdict.json (only when ALL tests pass)
```

Rules:
- **Angular/Java overlap:** Java build for object N may run in parallel with the Angular GREEN step of object N+1, never in parallel on the same object.
- Run tests with the Gradle Wrapper (`./gradlew test`; `.\gradlew.bat` on Windows), Angular unit tests headless, Playwright from `<angularTarget>/e2e/`. Record `Tests: N passed / N failed` in `migration-status.md`. Test status values: `RED`, `FAIL`, `PASS`, `PARTIAL`, `SKIP` (only with a documented, approved reason).
- **Failure loop:** failing tests go back to the generator with the failing output as context; repeat until green. A contract violation is fixed in backend or the real service, not by editing the test. Never weaken a test, threshold or gate to pass.
- An object is `COMPLETE` only when all tests pass and the verdict has no open CRITICAL/HIGH finding (security findings block exactly like failing tests). A `FAIL` verdict returns to the relevant generator.
- **Lift-and-shift:** Appian baseline bugs are reproduced, listed in `bugs-to-fix.md`, and any intentional difference is a deviation in `07-implementation/deviations.md` with an approver. Ambiguous business logic gets `// TODO: verify business logic` and is flagged; if architecturally significant, it becomes a `design-decisions-required.json` entry plus a Q-### and goes to the human.
- Never guess Appian structure; unresolved dependency on an unmigrated object means the plan is stale: re-run planning and plan validation before continuing.
- **Parallelism:** sequential by default. Run tasks in parallel only if the plan marks them parallel-safe (`parallelGroups`: no edges between them in `object-graph.json`) **and** config `pipeline.execution.mode` allows it. Never parallelise the same object, cycle-group members, or tasks writing the same files.
- `appian-component-creator` / `appian-interface-converter` are interactive-only (style-library repo); do not start them autonomously.

## 4. Documentation cadence and scaling tiers

After each batch, run the documenter (`documentation.md`, batch mode) and regenerate `migration-status.md` from `ssot/traceability.json`; between runs regenerate it from `progress.json`. Check `ssot/gap-annotations.json`: any OPEN CRITICAL/HIGH gap is re-delegated before the next wave. If a gap or a resolved decision changes what is left, re-run planning and plan validation for the remaining waves.

| Tier | Objects | Pacing |
|---|---|---|
| small | < 15 | 00 to 06 once, then loop all objects in wave order, document once at the end. Complexity scores and parallel groups are informational. |
| medium | 15 to 75 | Document after **every** wave; re-plan and re-validate if a wave changes the facts. |
| large | 75+ | Planner splits waves into `parallelGroups` and groups them into `increments[]` by component. Finish, document and (if `deliverable: true` and no outstanding `crossComponentDependencies`) ship one increment before the next. Re-plan/re-validate per wave. Expect several rounds of design decisions; re-check after each wave. |

Prefer finishing one increment over a little progress on all.

## 5. Final pass

After stage 07 completes for all objects: run **08 format**, then **09 quality** at project scope (coverage, CRAP, E2E, visual-diff verdicts, security findings). If 09 creates remediation tasks, return to 07 for them, then repeat 08 and 09. Then run the final review (`review.md`, all objects), the documenter in handover mode, and stage 10. Handover is blocked while any feature lacks parity evidence, any deviation lacks an approver, or any CRITICAL/HIGH gap is open. The human accepts; you never close the migration.

## 6. `progress.json` and status

`<workspace>/appian/progress.json` is the authoritative per-object checkpoint, written after every completed step (and before each delegation):

```json
{
  "application": "<app-name>", "startedAt": "<ISO>", "lastUpdatedAt": "<ISO>",
  "sizeTier": "SMALL|MEDIUM|LARGE", "currentWave": 1,
  "currentStep": "...", "nextStep": "...", "completedSteps": [ { "step": "", "name": "", "status": "COMPLETE", "completedAt": "<ISO>", "artifacts": [] } ],
  "objects": [ {
    "uuid": "...", "name": "...", "type": "Interface|RecordType|ProcessModel|...", "wave": 1, "componentId": "...",
    "currentPhase": "baseline|analyse|test|generate|run_tests|review|document",
    "phases": { "baseline": "done|in_progress|todo|skipped", "analyse": "...", "test": "...", "generate": "...", "run_tests": "...", "review": "...", "document": "..." },
    "testStatus": "RED|FAIL|PASS|PARTIAL|SKIP|null",
    "reviewVerdict": "PASS|PASS_WITH_WARNINGS|FAIL|null",
    "status": "PENDING|IN_PROGRESS|COMPLETE|BLOCKED|NOT_APPLICABLE|EXCLUDED",
    "blockedBy": null, "updatedAt": "<ISO>" } ],
  "pages": [ { "slug": "...", "verifyTier": "A|B", "coverageStatus": "done|todo", "captureStatus": "done|todo|not_applicable", "buildStatus": "done|in_progress|todo", "verifyStatus": "done|todo", "structuralStatus": "PASS|FAIL|null", "visualDiffScore": null, "visualDiffStatus": "PASS|PASS_WITH_GAPS|FAIL|null" } ],
  "summary": { "total": 0, "complete": 0, "inProgress": 0, "pending": 0, "blocked": 0, "notApplicable": 0, "excluded": 0 }
}
```

Update rules: set a phase `in_progress` (and object `IN_PROGRESS`) when it starts; `done` when it finishes; record `testStatus` after test runs and `reviewVerdict` after review; `BLOCKED` with `blockedBy` on rejection or failure; `AWAITING_MANUAL_APPROVAL` states belong to stage `result.json`, not here. Count `NOT_APPLICABLE` and `EXCLUDED` separately from `pending`, and leave both out of `total` progress percentages. Recalculate `summary` on every write. Build the `pages` list from the plan's interface tasks (`verifyTier` from the task file) and keep it in step with `assessment/library-coverage.json` and `assessment/visual-diff/`; there is no separate sitemap file to sync from. Stage-level status is the stage's `result.json` (`completed | awaiting-approval | blocked | skipped` plus `artifacts`). Keep writes minimal and valid JSON.

`migration-status.md` is a human projection (summary counts: tier, totals, open design decisions, open CRITICAL/HIGH gaps, plan verdict; then one table per object type with Name, UUID, generated artifact, Tests, Baseline, Test Status, Review, Notes). Never hand-edit `ssot/` or the plan; fix upstream and rerun.

## Source environment: read-only

The Appian source environment must never be modified. Only `list*`/`get*` Dev MCP functions are allowed to the three Appian-facing agents; never pass write functions to any other agent. If a delegated agent attempts a write, abort and surface it. Output goes only to the local workspace and the two target projects. Secrets never go into output or chat: redact (`<REDACTED>`), leave a `// TODO: [migration]` note, and have the team configure the real value in the new stack's secret store.

## Guardrails that apply

See [`../guardrails.md`](../guardrails.md).
- **Source read-only / tool isolation:** see above.
- **Approval gates:** 00, 04, 06 stop at `awaiting-approval`; only a human message approves.
- **Behaviour preservation:** lift-and-shift, `bugs-to-fix.md`, deviations with approvers.
- **Scope discipline:** one task at a time unless parallel-safe and allowed; new work becomes a task or Q-###.
- **Quality gates never bypassed:** failures loop back to the generator.
- **No over-engineering / no secrets or PII:** enforced through review; status files carry no secrets.
