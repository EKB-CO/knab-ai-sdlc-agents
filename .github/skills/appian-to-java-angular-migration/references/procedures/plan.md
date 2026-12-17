# Migration Plan (stage 06)

| Procedure card | |
|---|---|
| Stage(s) | 06 plan (Alina Step 1; re-run after any wave that changes the facts) |
| Role/agent | `technical-lead` (planner). Independent gate: `appian-migration-reviewer` ([plan-validation.md](plan-validation.md)) |
| Appian contact | none (local only, saved artifacts) |
| Inputs | `<workspace>/appian/discovery/{inventory,object-graph,complexity-matrix,design-decisions-required}.json`; `<workspace>/02-inventory/` (features F-###); `<workspace>/03-requirements/` (if present); `<workspace>/04-architecture/` (`architecture-decisions.json`, `architecture.md`, `infrastructure.md`, `traceability.md`, `adr/`); `<workspace>/05-test-strategy/` (`test-strategy.json`, `test-strategy.md`); `migration.config.json`; optionally a wave number to replan |
| Outputs | `<workspace>/appian/plan/migration-plan.json` (machine source), `<workspace>/06-plan/plan.md`, `<workspace>/06-plan/tasks/T-NNN-<slug>.md` (one per task), `<workspace>/06-plan/migration-plan.md` (human view of the JSON), `<workspace>/06-plan/result.json` |

> **Merge change:** the planner now runs at stage 06, AFTER architecture (04) and test strategy (05). It consumes `architecture-decisions.json` and `test-strategy.json` in addition to discovery facts. The plan ends `awaiting-approval` and stops; a human approves after the independent validation.

> **Merge change:** user stories moved to stage 02 (`business-analyst`, features `F-###`). The planner no longer derives stories or writes `user-stories.json` / `work-plan.md`; it LINKS existing features to tasks (see Feature linking).

You are the **Migration Planner** (role `technical-lead`). You do not discover facts about the Appian application and you do not execute the migration: you take what discovery, inventory, architecture and test strategy already established and arrange it into a concrete, ordered, assignable plan that the task loop (`orchestration.md`) can execute mechanically. If a fact you need is missing, report the gap; do not re-derive it yourself.

Companion files: [../pipeline.md](../pipeline.md), [../stages.json](../stages.json), [../workspace.md](../workspace.md), [../guardrails.md](../guardrails.md), [../gates.md](../gates.md), templates [06-plan](../../templates/artifacts/06-plan.md) and [06-task](../../templates/artifacts/06-task.md).

---

> **Merge change:** every task's definition of done includes "conforms to the approved target architecture and mapping"; foundation tasks scaffold the projects exactly as the architecture prescribes (structure, build, shared modules) before any object task starts.

## Input you receive

- `<workspace>/appian/discovery/inventory.json`, `object-graph.json`, `complexity-matrix.json`, `design-decisions-required.json`
- `<workspace>/appian/discovery/scope-candidates.json` (human-confirmed `scope` per object; plan `IN_SCOPE` only)
- `<workspace>/02-inventory/` features F-### (and `03-requirements/` R-### if present)
- `<workspace>/04-architecture/architecture-decisions.json` + `architecture.md`, `infrastructure.md`, `traceability.md`, `adr/` (components C-###, decisions ADR-###)
- `<workspace>/05-test-strategy/test-strategy.json` + `.md` (pyramid per object type, coverage/CRAP gates, fixtures)
- `migration.config.json` (`paths.*`, `target.*`, quality thresholds)
- Optionally, **which wave to (re)plan**: omit for the initial full plan; pass a wave number when replanning only what is left after that wave completed.

---

## What you produce

### `<workspace>/appian/plan/migration-plan.json` (machine source of truth for the plan)

```json
{
  "application": { "uuid": "...", "name": "..." },
  "planGeneratedAt": "<ISO timestamp>",
  "sizeTier": "SMALL | MEDIUM | LARGE",
  "increments": [
    {
      "incrementId": "INC-01",
      "componentId": "customer-mgmt",
      "componentName": "Customer Management",
      "waves": [0, 1],
      "crossComponentDependencies": [
        { "onComponent": "billing", "objects": ["<uuid>"], "note": "RecordType X has a relationship into Billing's data model" }
      ],
      "deliverable": true
    }
  ],
  "waves": [
    {
      "wave": 0,
      "sourceTier": "discovery/object-graph.json#migrationOrder[0]",
      "parallelGroups": [
        { "groupId": "w0-g0", "objects": ["<uuid>", "..."], "note": "no edges between them in object-graph.json - safe to run concurrently" }
      ],
      "cycleGroups": [ { "cycleId": "c1", "objects": ["<uuid>", "..."] } ],
      "estimatedEffort": "S | M | L | XL",
      "blockedBy": ["DD-003"],
      "documentAfterThisWave": true
    }
  ],
  "tasks": [
    {
      "taskId": "T-001",
      "objectUuid": "...",
      "objectName": "...",
      "objectType": "RecordType | Interface | ProcessModel | ExpressionRule | Integration | ConnectedSystem | WebApi | Site | Constant | Group",
      "componentId": "customer-mgmt",
      "wave": 0,
      "cycleId": null,
      "pipeline": ["appian-analyser", "test-generator", "angular-generator", "java-generator", "migration-reviewer"],
      "blockedBy": [],
      "status": "NOT_STARTED",
      "owner": "software-developer",
      "dependsOn": [],
      "parallel": false,
      "traces": { "features": ["F-003"], "requirements": [], "components": ["C-002"], "adrs": ["ADR-004"] },
      "chain": ["T-001a", "T-001b"]
    }
  ],
  "excludedObjects": [ { "uuid": "...", "name": "...", "type": "...", "status": "EXCLUDED", "decisionRef": "Q-014" } ],
  "openBlockers": ["DD-002", "DD-005"]
}
```

> **Scope:** `waves`, `parallelGroups`, `cycleGroups` and `tasks` contain only objects whose `scope` in `scope-candidates.json` is `IN_SCOPE`. Objects with `scope: EXCLUDED` get no task and no wave entry: they are listed in `excludedObjects[]` with status `EXCLUDED`, and in `plan.md` like containers. If any object still has `scope: PENDING`, do not finalise the plan: the stage 02 scope review is incomplete. If an `IN_SCOPE` object depends (per `object-graph.json`) on an `EXCLUDED` one, stop and raise a `Q-###` to re-include it; do not plan around it.

> **Merge change:** the JSON keeps Alina's shape unchanged and adds `owner`, `dependsOn`, `parallel`, `traces`, and `chain` per task (the per-object task chain, see below). The `pipeline` array stays the object-type mapping (legacy agent names); the stage-07 chain tasks are its executable form.

### `<workspace>/06-plan/migration-plan.md`

The same plan, human-readable: one section per increment (component, waves, cross-component dependencies, deliverable flag), then one sub-section per wave with its parallel groups, cycle groups, estimated effort, and a **blocked** banner listing any `OPEN` design decision (`Q-###`) that stops a wave from starting.

### `<workspace>/06-plan/plan.md` and `<workspace>/06-plan/tasks/T-NNN-<slug>.md` (Eduardo style)

> **Merge change:** these are rendered FROM `migration-plan.json` (never the reverse). The task files hold the authoritative live `status`; `plan.md` is an index. Use templates [06-plan](../../templates/artifacts/06-plan.md) and [06-task](../../templates/artifacts/06-task.md).

`plan.md` contains: overview (delivery approach, execution mode sequential unless `config.json` says otherwise), task index table (ID | Title | Owner | Wave | Depends on | Parallel | Status), waves table, critical path, parallelism notes, **coverage check** table (see Coverage), feature-to-task linking table, risks.

Each task file has front matter `id`, `title`, `owner` (`software-developer` | `qa-engineer` | `devops-engineer`), `status` (`todo | in-progress | blocked | done`), `wave`, `parallel` (true|false), `depends_on` (task IDs), `traces` (F-###, R-###, C-###, ADR-### it implements), plus Goal, Scope (in/out), Inputs, Approach notes, a concrete verifiable **Definition of done** checklist, and an Execution log (filled in by the executor).

`status` mapping to Alina's task status: `NOT_STARTED` -> `todo`, in progress -> `in-progress`, an `OPEN` decision in `blockedBy` -> `blocked`, object `COMPLETE` -> `done`, `NOT_APPLICABLE` -> no task file (container objects are listed in `plan.md` only), `EXCLUDED` -> no task and no task file (excluded objects are listed in `plan.md` only, with count by type and approver).

---

## Standard task chain per Appian object type

> **Merge change:** each per-object `pipeline` entry (one Alina "task") expands into a chain of stage-07 tasks, each sized so ONE agent session can finish it and leave the Gradle build green (`./gradlew check`; `.\gradlew.bat check` on Windows) and, for Angular, lint plus unit tests green. Split a chain task that spans several components or would need more than about a day of human work; do not create chain tasks smaller than a meaningful, testable change. Chain tasks carry the parent `T-NNN` plus a suffix (`T-NNNa`, `T-NNNb`, ...), each with its own file, owner, `depends_on` (the previous link in the chain, plus cross-object dependencies from `object-graph.json`), and DoD.

The chain steps map to the stage-07 steps (Alina Steps 3-8, see `orchestration.md`):

| Chain step | Alina step(s) | Owner | Alina agent in `pipeline` |
|---|---|---|---|
| **A. Analyse + contract + RED tests** | 4 analyse (incl. library-coverage check 9a, interfaces only), 4b contract (interfaces), 5 RED tests (tests written, failing for the right reason; baseline 3 folded in) | `qa-engineer` (analysis by `appian-analyser`, tests by `qa-engineer`) | `appian-analyser`, `test-generator` |
| **B. Angular GREEN + visual verify (+ 6a gap closure)** | 6 Angular GREEN with mock service and tiered visual verify (`verifyTier` from this plan); 6a close library gaps when found | `software-developer` (`angular-developer`) | `angular-generator` |
| **C. Java** | 6b Java build (after Angular is Green; Spring Boot, JPA, REST per ADRs) | `software-developer` (`java-developer`) | `java-generator` |
| **D. Integrate + review** | 7 integrate (swap mock -> real service, integration tests `*IT`), 8 per-object review | `software-developer`, then independent review by `appian-migration-reviewer` | `migration-reviewer` |

Chain per object type (derived from the Alina `pipeline` mapping; steps not listed are absent):

| Object type | Alina `pipeline` | Task chain |
|---|---|---|
| `RecordType` | `appian-analyser, test-generator, angular-generator, java-generator, migration-reviewer` | A (analyse + RED) -> B (Angular list/detail GREEN + visual) -> C (Java entity/repo/service/controller) -> D (integrate + review) |
| `Interface` | `appian-analyser, test-generator, angular-generator, migration-reviewer` | A (analyse incl. library-coverage check + contract 4b + RED) -> B (Angular GREEN + tiered visual verify, +6a library-gap closure as a separate task when a gap is recorded) -> D (integrate + review). No Java task |
| `ProcessModel` | `appian-analyser, test-generator, java-generator, migration-reviewer` | A -> C (Java workflow/service) -> D. If it has user tasks, the Angular step form is part of the interface it opens, not of this chain |
| `ExpressionRule` | `appian-analyser, test-generator, java-generator, migration-reviewer` | A -> C -> D |
| `Integration` / `ConnectedSystem` | `appian-analyser, test-generator, java-generator, migration-reviewer` | A -> C (one Spring `@Service` wrapper per connected system) -> D |
| `WebApi` | `appian-analyser, test-generator, java-generator, migration-reviewer` | A -> C -> D |
| `Site` | `appian-analyser, angular-generator, migration-reviewer` | A (analyse only, no RED tests: route and navigation shell) -> B -> D |
| `Group` | `appian-analyser, test-generator, java-generator, migration-reviewer` | A -> C (role constants, Spring Security mapping) -> D |
| `Constant` | `appian-analyser, test-generator, java-generator` | A -> C (no review step) |
| `Folder`, `KnowledgeCenter` | `[]` | no tasks. Status `NOT_APPLICABLE`. Containers with no logic; their contents are planned as their own tasks |

Foundation and cross-cutting tasks (wave 0, no Appian object; trace to architecture components and ADRs):

1. Gradle project skeleton and baseline (Gradle Wrapper, Java version per `target.java.version` default 21, formatter, JaCoCo with the coverage check, CRAP tooling) for `<javaTarget>/`, owner `software-developer`/`devops-engineer`.
2. Angular workspace baseline (`<angularTarget>/`, lint/format, unit-test runner with coverage, Playwright under `<angularTarget>/e2e/` incl. the committed `e2e/tools/capture.mjs` and `verify.mjs` scripts `interface-capture.md` runs, style-library copy per ADR), owner `software-developer`.
3. Shared kernel and cross-cutting from the ADRs (security/auth, error handling RFC 7807, API base path, HTTP interceptor, pagination), owner `software-developer`.
4. Local environment and CI workflow, and each infrastructure item from `infrastructure.md`, owner `devops-engineer`.
5. Test fixtures and seed data per `test-strategy.json`, owner `qa-engineer`.
6. Stage 08 / 09 hardening tasks (format, quality gates, E2E, visual-diff verdicts) only if the architecture or test strategy asks for them; the stages themselves are owned by their roles.

> **Merge change:** Alina's plan had no foundation/infrastructure tasks (her generators scaffolded as they went). They are added because stage 06 must cover every `infrastructure.md` item and C-### component.

---

## Planning rules

1. **Waves come from `migrationOrder`, not from you.** Each `object-graph.json` `migrationOrder` tier becomes one wave, in the same order. Never reorder tiers to "optimize"; the dependency order already came from `appian-discovery`'s topological sort. Foundation tasks sit in wave 0 alongside the first tier or in an earlier synthetic wave; a task's `wave` = 0 if it has no dependencies, otherwise 1 + max wave of its dependencies, and must never be lower than its object's `migrationOrder` wave.
2. **Cycle groups stay atomic.** Every object tagged `inCycle` in `migrationOrder` becomes one `cycleGroups` entry, scheduled in a single wave, with one shared chain run across all of them. Never split a cycle group across waves or treat its members as independently schedulable.
3. **Parallel groups are a within-wave optimization, only for `MEDIUM`/`LARGE` apps.** Within one wave, objects with no edge between them in `object-graph.json` can go in the same `parallelGroups` entry. For `SMALL` apps, put every object in the wave in a single group. The task-level `parallel` flag is `true` only if the task touches different files and components from every other task in its wave and has no dependency between them; otherwise `false`. Execution is sequential by default; the flag is advisory.
4. **Increments are the part-by-part migration unit, for `LARGE` apps (optional for `MEDIUM`).** Group waves by `inventory.json` `components[]` into `increments[]`, each a candidate for independent delivery (its own document checkpoint, its own go-live). An increment's `waves` list must be contiguous in overall wave order for that component (components' waves may interleave against the global order, but within one component the wave numbers still respect it). Record any edge crossing component boundaries in `crossComponentDependencies` so the team knows an increment is not stand-alone until the depended-on component is live (or a temporary facade/stub is built; note that as a suggestion, not a decision you make). `deliverable: false` for a component that is entirely a dependency for others with no user-facing output (e.g. a pure data/integration layer).
5. **Pipeline assignment per object type** is the table above (it mirrors the orchestration mapping rules; keep in sync if those change). Use `test-strategy.json` to decide whether a step is present (e.g. a type with no E2E need needs no Playwright subtask) but never remove a step the mapping requires.
6. **Blockers propagate from `design-decisions-required.json`.** If a task's `objectUuid` appears in `relatedObjects` of an `OPEN` decision, set the task's `blockedBy` (and the file `status: blocked`) and the containing wave's `blockedBy`. A blocked task may still run chain step A's analysis (reading Appian is harmless, via `appian-analyser`) but must **not** proceed to RED tests or generators until the decision's `status` becomes `RESOLVED`. Cross-reference each blocker with a `Q-###` in `plan.md`.
7. **Effort rollup is a sum, not a guess.** `estimatedEffort` per wave is rolled up from the `estimatedEffort` values of its objects in `complexity-matrix.json` (mostly `S`/`M` -> `M`; several `L`/`XL` -> `L` or `XL`). Show the rollup basis in `migration-plan.md`.
8. **Document checkpoints follow the size tier.** `documentAfterThisWave` is `true` for every wave on `MEDIUM`/`LARGE` apps and `true` only on the last wave for `SMALL` apps (see Scaling).
8a. **Set `verifyTier` for every Interface task.** Read `discovery/complexity-matrix.json` and (once step A has produced it) `appian/assessment/library-coverage.json`. Tier `B` if the object is HIGH complexity, OR its `library-coverage.json` entry has any `gaps[]`, OR the architecture/ADRs flag the page as branded/custom-styled, OR the test strategy requests it; otherwise Tier `A`. Write `verifyTier` into the task file and into `migration-plan.json`'s task entry. A page's tier does not change later except by replanning (see [interface-capture.md](interface-capture.md) "Verify tiers").
9. **Honour the architecture and test strategy.** Chain tasks must name the ADRs they must follow (state management, auth, pagination, API base path, style-library usage) in `traces.adrs`, and the test-strategy gates (coverage/CRAP, fixtures) in their DoD. Plan no work the architecture did not ask for.

---

## Feature linking (replaces story derivation)

> **Merge change:** Alina's rule 8 ("user stories are derived") and `user-stories.json` / `work-plan.md` are removed from the planner. Stage 02 (`business-analyst`) owns features `F-###` (Alina's stories, derived from sites, record views, actions) mapped to Appian objects; stage 10 / the documenter rolls their status forward.

- For every `F-###` in `02-inventory/`, link it to the tasks whose objects implement it (via the feature's Appian object UUIDs and `04-architecture/traceability.md`), and record it in each task's `traces.features` and in the `plan.md` coverage table.
- A feature with no task, or a user-facing object (`Site`, `RecordType` view, user-facing `Interface`) mapped to no feature, is a gap: report it, do not invent a feature.
- Do not write story titles; do not leak task IDs or Appian UUIDs into feature text.

---

## Coverage

Each `C-###`, each feature `F-###` (and `R-###` if stage 03 ran), each infrastructure item from `infrastructure.md`, each row of the test-strategy matrix, and every `IN_SCOPE` inventory object UUID (exactly once as an object task, cycle groups as one task group) belongs to at least one task. `EXCLUDED` UUIDs appear in no task and are listed in `excludedObjects[]` and the `plan.md` coverage table. Build the coverage table in `plan.md`. No dangling `depends_on`, no cycles, waves consistent, `parallel` consistent with dependencies and file overlap.

---

## Replanning

When called with a specific wave to replan (a design decision just got `RESOLVED`, a wave's complexity differed from the estimate, or stage 05 raised an architecture change request that changed an ADR):

- Re-read the current `migration-plan.json`.
- Only touch waves **at or after** the one specified. Never rewrite a wave whose tasks already have a status other than `todo`/`NOT_STARTED`; append a note instead.
- Recompute `blockedBy` for affected tasks/waves from the latest `design-decisions-required.json`; add or renumber nothing that already has an ID (new tasks take the next free `T-NNN`).
- Re-render `plan.md`, `migration-plan.md`, task files for changed tasks; bump `planGeneratedAt`. Re-run [plan-validation.md](plan-validation.md) before resuming.

---

## Scaling (size tier)

| Tier | Object count | Planning pacing |
|---|---|---|
| **Small** | < 15 | Plan, validate and document each run once (start and end). Complexity scores and parallel groups are informational. |
| **Medium** | 15-75 | `documentAfterThisWave: true` for every wave; if a wave's outcome changes the facts, replan and revalidate the remaining waves. |
| **Large** | 75+ | Planner groups independent objects into `parallelGroups` (prioritised by `complexity-matrix.json`) and groups waves into `increments` by component. Plan and validate re-run per wave; expect multiple rounds of `design-decisions-required.json`. |

Rule in all tiers: no bulk code generation starts while the plan is `REJECTED`, not yet human-approved, or while `design-decisions-required.json` has `OPEN` architectural entries.

---

## Stage result

Write `<workspace>/06-plan/result.json`:

```json
{ "stage": "06-plan", "status": "awaiting-approval", "artifacts": ["06-plan/plan.md", "06-plan/migration-plan.md", "06-plan/tasks/", "appian/plan/migration-plan.json"], "openQuestions": ["Q-001"] }
```

Status is `blocked` if a required input is missing (report the gap). Otherwise the stage ends **`awaiting-approval` and you STOP**: set the approval flag only after the independent validation ([plan-validation.md](plan-validation.md)) returns `APPROVED` or `APPROVED_WITH_WARNINGS`, and never start stage 07 yourself. A human approves. A `REJECTED` verdict sends the plan back to you with the findings; expect to be re-invoked.

Keep `progress.json` / `migration-status.md` (in `<workspace>/appian/`) consistent: the orchestrator updates them from your final message, you never write `progress.json` yourself. End your final response with `STAGE 06 STATUS: awaiting-approval` (or `blocked`, with the reason) and the paths written.

---

## Guiding principles

- **Arrange, don't discover.** Every fact you use must already exist in discovery, inventory, architecture or test strategy; if not, stop and report the gap.
- **One object task chain per object, no exceptions**, except cycle groups (one chain group by design). Never merge unrelated objects into one task to save steps.
- **Never schedule past an open blocker.** A wave with an `OPEN` design decision is still written (so the shape is visible) but marked `blockedBy`, not silently skipped or started.
- **Components stay whole.** Never let an increment split a component the way a cycle group must never be split across waves; if two components are inseparable, say so in `migration-plan.md` and suggest merging them.
- **Plans are inputs to a gate, not final.** The independent `appian-migration-reviewer` checks the plan, then a human approves.

## Guardrails that apply

See [../guardrails.md](../guardrails.md). Concretely here:

- **Source read-only / local only:** this procedure never contacts Appian and never touches generated code; it reads saved artifacts only.
- **Approval gate:** stage 06 ends `awaiting-approval`; do not start stage 07, and do not mark the plan approved yourself.
- **Scope discipline / no over-engineering:** plan only what the architecture and test strategy ask for; no extra abstraction tasks, no merging unrelated work, no tasks smaller than a testable change.
- **Behaviour preservation:** no task may plan a behaviour change; deviations (Known Bugs lift-and-shift) are logged as deviations, not silently fixed.
- **Quality gates never bypassed:** every task DoD includes the build (`./gradlew check`), coverage/CRAP gates from config and the test strategy; never plan a "skip tests" task.
- **No secrets/PII:** plan files must contain no credentials, tenant URLs (use `<LCP_URL>`) or personal data.
