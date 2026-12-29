# AI Factory to Copilot kit: what became what

For each part of the factory: where its logic lives in the kit, or why it is not there. Paths are inside the skill
`.github/skills/convert/`; `<spring>` is `java/skills/java-spring-conversion/`. The factory is the source
(`docs/FRONTEND-PIPELINE.md`, `BACKEND-PIPELINE.md`, `APPIAN-PIPELINE.md`, `DOTNET-PIPELINE.md`, `REVIEW-PROCESS.md`,
`config/steps.yaml`, `config/rules`, `config/capabilities`, `config/lessons.yaml` in the AI Factory repository).

## Pipeline steps

| Factory step | Kit |
|---|---|
| Run record, workspace copy, initial commit | `run.json`, branch `conv/<slice>`, read-only source (`stages/01-intake.md`) |
| Prerequisites scan and missing-value handling | `stages/02-prerequisites.md`: names only, values from the environment, mock/skip/warn/block without asking |
| Discovery (monorepo, stack, inventory, capabilities) | `stages/03-discovery.md` plus `sources/<source>/inventory.md` (Spring kinds: `<spring>/sources/<source>/inventory.md`); read by the agent instead of ts-morph or Roslyn |
| Run the original | `sources/<source>/oracle.md` (Spring kinds: `<spring>/sources/<source>/oracle.md`) (React serve and proxy, Node scratch services; a .NET original is never started) |
| Quality Agent: test assessment, baseline, mutation | `stages/04-oracle.md` (`test-assessment.md`) |
| Capture behaviour or contract, stability, floor, oracle checkpoint | `sources/<source>/oracle.md` (Spring kinds: `<spring>/sources/<source>/oracle.md`), `references/oracle-gates.md`, `gates/oracle.md` |
| Decide (catalog, scoring, precedent, replacements) and decisions checkpoint | `stages/05-decide.md`, `sources/<source>/capabilities.md` (Spring kinds: `<spring>/sources/<source>/capabilities.md`), `gates/decisions.md` |
| Plan (units, order, rules) | `stages/06-plan.md`, `unit-order.mjs` |
| Test plan (acceptance criteria) | `references/test-plan.md` |
| Scaffold (Angular and Spring templates) | `targets/angular/overview.md`, `<spring>/targets/spring/overview.md` |
| Convert (context pack, per-unit check, fix loop, arena) | `stages/08-convert.md`, `repair-discipline.md`; arena dropped |
| Incremental route e2e, Verify, triage, contract replay | `stages/09-verify.md`, `contract-diff.mjs` |
| Code quality, unit tests, coverage bands | `stages/10-quality.md`, `coverage-summary.mjs` |
| Project-context review | `stages/11-review.md`, `references/context-review.md`, `conv-reviewer` |
| API and security review | `stages/11-review.md`, `references/api-security-review.md` |
| Final verify, combined check | `stages/12-final-verify.md` |
| Report (metrics, summary, numbers rule) | `stages/13-report.md`, `references/report-format.md`, `check-report-numbers.mjs` |
| Final checkpoint, redo | `gates/final.md`, `conv-state.mjs reset` |
| Appian: export reader, SAIL, BPMN generation, schema, rule cases | `<spring>/sources/appian-logic/` (procedures by hand) |
| Appian UI: manifest from inventory, upstream OpenAPI | `sources/appian-ui/overview.md` |
| .NET: Roslyn inventory, facade, Mongo to Postgres | `<spring>/sources/dotnet/overview.md`, `<spring>/sources/dotnet/mongo-to-postgres.md` |

## LLM roles

| Factory role | Kit |
|---|---|
| `frontend_converter`, `backend_converter` (and arena contestants) | `conv-frontend-converter`, `conv-backend-converter` |
| `e2e_test_author` | `conv-oracle-author` with `sources/react/oracle.md` |
| `test_strategist` | `conv-planner` with `test-plan.md` |
| `unit_test_author`, `backend_test_author`, `test_author` | `conv-test-author` |
| `context_reviewer`, `api_security_reviewer` | `conv-reviewer` |
| `reporter` | `conv-reporter` |
| `decision_proposer` | `conv-decision-analyst` (unknown capabilities) |
| `discovery_answerer` | `conv-discovery` (answers only from cited code; otherwise records unknowns) |
| Arena critic, judge, merger | dropped |
| `workflow_planner`, `workflow_coordinator`, run assistant, review chat | dropped (`conv-lead` and deterministic state do this locally) |

## Plain-code pieces that the kit replaces with procedure or a small script

| Factory code | Kit replacement |
|---|---|
| react-analyzer, dotnet-analyzer, Appian export reader | the agent reads the slice; recorded in `inventory.json` with file evidence |
| Planner order (Kahn with phase tie-break) | `unit-order.mjs` |
| Probe builder, contract recorder and comparer | `replay.py`, `deep_test.py`, probe procedure in `oracle.md`, `contract-diff.mjs` (compare, volatile, openapi-subset) |
| Decision scoring and registry facts | rubric in `stages/05-decide.md`, facts looked up live |
| Coverage parsing, bands | `coverage-summary.mjs` |
| Report number validation | `check-report-numbers.mjs` |
| Step results and run state in Postgres | `run.json` statuses, `conv-state.mjs` |
| Sandbox containers, mocks | `conversion-kit/docker/Dockerfile`, `conversion-kit/docker/compose.scratch.yaml` |

## Settings

`config/steps.yaml` retry and gate settings became `conversion.profile.yaml` (`steps`, `gates`). Changes: the coverage
gate is `blocking` at 0.90 (Knab bars) instead of `warn` at 0.85; CRAP is a profile gate in `warn` until a recorded
measurement exists; the `behaviour`, `contract` and `visual` gates stay blocking quality checks.

## Deliberately not in the kit

- Arena and judge panels: replaced by one independent reviewer and non-blocking evidence checkpoints. A later manual
  checkpoint edit can request rework.
- Factory database, CMS, event log, usage statistics, MCP server and access control, model registry and routing, mesh,
  spend guard, gateway-outage handling. Copilot sessions have none of these; state is files.
- Embedding and semantic search of logs, rule promotion across runs, judge calibration. Lessons are a file
  (`references/lessons.md`) and only become precedent when deliberately added later.
- Workflow orchestration of several pipelines, merge-frontend, merge-backend and the CI/CD builder. Ordering guidance
  only (`stages/01-intake.md`); merges and pipelines are the team's own.
- Headless runners and dmtools. The kit is for interactive use or one continuous `copilot -p` call inside a container.

## Fidelity gaps to know about

1. **Inventories are read, not parsed.** The factory's analyzers are exact; a read of a large slice can miss a file. The
   discovery exit check (every in-scope file classified) and small slices are the mitigation.
2. **Appian and .NET are the weakest.** Real Appian export layout is unverified; SAIL semantics rely on the rules page; BPMN
   is written by procedure, not generated by code. There is no recorded oracle for running process instances.
   A .NET original is never started: without recordings its contract is derived from the code.
3. **No automatic model ladder.** Escalation records the limitation; the kit records attempts but cannot change Copilot
   models itself.
4. **No isolation by construction.** The read-only source is a convention backed by an optional Copilot hook, a read-only mount in the container
   and a separate workspace clone; outside the container it relies on the agent following the rules.
5. **Numbers are checked after the fact** by a script, not produced by one.
