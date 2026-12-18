# Workspace layout, identifiers and statuses

Configuration is `migration.config.json` at the consumer root (seed:
`templates/migration.config.json`). Paths below are relative to the consumer root.
The workspace directory (`paths.workspace`, default `migration`) has two parts:

- **Stage directories** `<workspace>/NN-name/` hold the human-reviewable stage documents
  and each stage's `result.json`.
- **`<workspace>/appian/`** holds the machine-readable Appian evidence and per-object loop
  state (the original Appian pipeline's `migration-output/` tree).

Generated code never lives in the workspace: Java in `paths.javaTarget`, Angular in
`paths.angularTarget`, infrastructure in `paths.infra`; tests sit inside those projects.

**Which is authoritative?** The JSON in `appian/` is the source for tooling and agents;
stage documents (`architecture.md`, `plan.md`, `test-strategy.md`, ...) are rendered from it
plus decisions. Change the source, then re-render; never hand-edit both. Approval applies
to the stage document revision a human actually reviewed.

```text
migration.config.json
<workspace>/
  00-intake/            intake.md, result.json
  01-discovery/         codebase-map.md, result.json
  02-inventory/         inventory.md, features/F-###.md, result.json
  03-requirements/      requirements.md (optional)
  04-architecture/      architecture.md, infrastructure.md, traceability.md, validation.md, adr/ADR-###-*.md, result.json
  05-test-strategy/     test-strategy.md, result.json
  06-plan/              plan.md, tasks/T-###-*.md, result.json
  07-implementation/    deviations.md, task reports, result.json (per task or per approved plan)
  08-format/            format-report.md
  09-quality/           quality-report.md
  10-handover/          parity-report.md, runbook.md, deviations-register.md
  appian/               (machine evidence, from the Appian pipeline)
    progress.json            per-object, per-phase checkpoint (session resume)
    migration-status.md      human summary regenerated from progress.json / ssot/traceability.json
    bugs-to-fix.md           lift-and-shift baseline failures carried over
    source/css-profile.txt   optional manual CSS Profile export
    discovery/               inventory.json, object-graph.json, scope-candidates.json, complexity-matrix.json, design-decisions-required.json
    plan/                    migration-plan.json (+ .md), plan-verdict.json, plan-review.md,
                             user-stories.json + work-plan.md (stage 02 feature view), architecture-decisions.json (+ .md), test-strategy.json
    analysis/<ObjectName>.json
    assessment/              library-coverage.json (written by appian-analyser, from layoutTree, no browser); captures/ (Tier-B pages only: <slug>.png, theme-vars.json, capture-meta.json) and visual-diff/ (both tiers), written only by appian-interface-capture
    reviews/<ObjectName>-review.md, <ObjectName>-verdict.json (and _final-* for stage 10)
    ssot/                    data-model.json, CDT-catalogue.json, seed-data.json, rules-catalogue.md, business-rules.json,
                             integration-register.json, schema-hints.json, security-matrix.json, design-tokens.json,
                             traceability.json, gap-annotations.json, diagrams/
<javaTarget>/               Gradle project (src/main, src/test incl. *IT)
<angularTarget>/            Angular project; src/app/shared/contracts/<feature>/, appian-style-library copy, e2e/
<infra>/                    IaC
```

## Identifiers
`F-###` feature (the user-story view of Appian sites, record views, actions, processes),
`R-###` requirement, `C-###` component (Appian folder/site grouping or cluster),
`ADR-###` decision, `T-###` task, `Q-###` open question, `DEV-###` approved deviation,
`DD-###` Appian design decision (cross-referenced to a `Q-###`). IDs are unique,
zero-padded, never reused or renumbered. Every artifact cites the upstream IDs it derives
from (task -> F/R/C/ADR, component -> F/R). Appian objects are cited by name and UUID.

## Statuses
- Stage result `status`: `completed`, `awaiting-approval`, `blocked`, `skipped`.
- Task: `todo`, `in-progress`, `blocked`, `done`.
- Object scope (`scope-candidates.json`): `PENDING` (not yet decided), `IN_SCOPE`, `EXCLUDED`. Decided by a human at stage 02, ratified at stage 04. An `EXCLUDED` object has no task and carries the status `EXCLUDED` in `progress.json` and `traceability.json` (like `NOT_APPLICABLE`, it is ignored in done counts).
- Object in the loop: as in `progress.json` (phase per Appian step: baseline, analyse, contract,
  test RED, Angular GREEN, Java, integrate, review) and `migration-status.md`.
- Parity: `proven`, `proven-with-deviation`, `unproven`.
- Design decision: `OPEN`, `RESOLVED` (with rationale) or an explicitly labelled default.

## Writing artifacts
Markdown for a reader who has not seen the conversation: short, factual, `assumption:` /
`inferred` markers, Mermaid for diagrams, update in place, no stale copies. Cite the Appian
object and expression location for every claim about source behaviour. A stage treats earlier
artifacts as the source of truth; a later stage that finds one wrong records the issue and
routes back to the owning stage. Re-running an earlier stage marks dependants possibly stale.

## `result.json`
Each stage writes `{ "version": 1, "stage": "NN", "status": "...", "summary": "...",
"artifacts": ["relative/to/stage/dir"], "blockers": [...] }` using the same contract as
the `net-to-java-migration` skill's execution reference (paths relative to the stage
directory; real, nonempty, unlinked files; `blocked` needs a nonempty `blockers` array;
stage 07 adds `taskId`). The bundled offline validator of that skill is tied to the
.NET configuration shape and is **not** used here.
