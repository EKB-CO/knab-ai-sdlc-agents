# Backlog: what the team operating model still needs in this library

> **Status: working list, 2026-12-18.** Compiled from a read-only review of every agent, skill, script and workflow
> in this repository against the [team operating model](TEAM_OPERATING_MODEL.md). Ids in brackets (`A4`, `S1`,
> `C6`, ...) refer to the "Improvements to build" tables of that document. Evidence paths are relative to the repo
> root. Update the **Status** column (`todo`, `doing`, `done`) in PRs as work lands.

**Where things stand.** No agent or skill knows the team model yet: nothing mentions `team-sync`, `knab-team-work`,
`migration-map`, `slices.json`, `contract.lock` or lane files. Role profiles, `scripts/validate-catalog.py` and the
sync-back tooling exist but are **not on `main`** (they are on `feature/team-operating-model` and
`feature/skill-sync-tooling`). Many items are partly there and have a good base: discovery has UUIDs, reachability and
extra roots, BA has change mode and a Portfolio Index, and QA has scenario traceability and a release gate.

**Phases** (from [phasing](operating-model/09-rollout-and-decisions.md#phasing-and-staffing)): **P1** pilot on one small Appian
application, **P2** an M-size Appian application plus one .NET module, **P3** UAT, fix lane and gap rounds. In P1
everything not built yet is done by hand. **Size:** S under 2 days, M up to a week, L more than a week.

---

## 1. Decisions to take before building

These are conflicts between the existing skills and the model. Each one changes what gets built, so decide them first.

| # | Conflict found | Proposal | Decides | Status |
|---|---|---|---|---|
| D1 | **App id.** BA and QA tools require an uppercase code of up to 8 characters (`.github/skills/appian-qa-testing/tools/qa.py:445`, `appian-ba-analysis/RUN-SEQUENCE.md:56`). The templates use `loan-app`. | Keep both: `apps.json` holds `id: loan-app` and `code: LOAN` | Anton, Eduardo | todo |
| D2 | **Object ids.** BA object ids `OBJ-nnnn` are numbered by position (`appian-ba-analysis/tools/inv_merge.py:89`), and stories cite `OBJ-` ids, not UUIDs | Stories also cite UUIDs (A4). Every join between the two tracks uses UUIDs | Anton, Alina | todo |
| D3 | **What a component is.** Discovery has one `componentId` (`C-###`) per object. BA epics come from capabilities (`CAP-##`). The model uses the entry-point UUID, many-to-many | Choose one meaning. It becomes the Jira epic | Eduardo, Alina, Anton | todo |
| D4 | **What a slice is, and the lane order.** The conversion kit slices by side: backend first, then Angular (`conv-intake-router/SKILL.md:15-24`). The Appian skill finishes Angular before Java (`appian-to-java-angular-migration/references/procedures/angular-generation.md:330`). The model has vertical slices with Java and Angular in parallel against a mock | Choose one. It decides the contract-first work and the slicer | Eduardo, Mindia | todo |
| D5 | **Stage and status vocabularies.** There are four: the conversion kit's 13 named stages, net and Appian stages 00–10, lane stages, and `migration-map` statuses | One mapping table in the operating model | Eduardo | todo |
| D6 | **Folder layout.** BA writes `apps/<APP>/{work,inventory,stories,verification}` and `registry/`. Discovery writes `<workspace>/appian/discovery`. QA writes `apps/<APP>/qa`. The model expects `_app/discovery`, `_app/inventory`, `_app/reconciliation` | Cheaper: adapt the model to the tools' layout under `apps/<app>/` rather than rewrite the tools | Svetlana, Eduardo | todo |
| D7 | **Jira automation.** The headless Jira loop (`.github/workflows/knab-jira-sm.yml`, `templates/client-repo/dmtools/runners/generic/jira-sm.json`, `scripts/pipeline/jira-rework-signal.sh`) changes statuses and labels and starts agent runs. The model writes Jira in one direction only, from the repo | Keep `JIRA_SM_ENABLED` off for the migration Jira project, or align the two | Svetlana, Eduardo | todo |
| D8 | **Push and Jira rules.** Every agent and `.github/instructions/common.instructions.md:8` say "no push, no tracker changes". `team-sync` pushes to `knab-team-work` and comments in Jira | Allow it for the `team-sync` script and the bot, never for agents | Svetlana | todo |
| D9 | **QA boundaries.** The QA skill must not reconcile or mark anything accepted, and its gate covers the whole application (`appian-qa-testing` `execution.md:29,37`). The model has QA write R3 and R4 records, record UAT `accepted` and gate per component | Reword the QA contract: QA adds records, BA resolves them, and QA records a client sign-off | Oleksii, Oleksandr, Anton | todo |
| D10 | **Unmerged branches.** Profiles and catalog CI are not on `main` | Merge `feature/skill-sync-tooling` and `feature/team-operating-model` | Svetlana | todo |

---

## 2. Work per person

### Svetlana (AI Factory engineer): library, CI and agentic tooling

| # | Work | Base to reuse | Size | Phase | Status |
|---|---|---|---|---|---|
| SV1 | JSON schemas for catalog, scope map, slices, migration map (with `accepted`, `reopened`, `out-of-scope`, `deferred`), discrepancies and lane file front matter, plus `scripts/validate_team_work.py` and tests (A6, B2, C2, C3) | inventory schemas only (`appian-ba-analysis/agents/appian-inventory/schema/`) | M | P1 | todo |
| SV2 | Shared writer script for `discrepancies.json` (unique ids, schema check), used by the reconciler, QA and reviewers (A6, C2) | BA `findings.json` shape (`appian-ba-analysis/agents/shared/change-mode.md:11-19`) | M | P1 | todo |
| SV3 | Reconciler: layer 1 script (UUID coverage, orphans, dependency diffs) and agent; layer 2 later (A5, B6) | none | M–L | P1 (layer 1) | todo |
| SV4 | `knab-team-work` bootstrap: scaffold script or GitHub template, `CODEOWNERS` with the backups (Mindia, Ievgen, Aykui), workflows for validation, status generation and the stale-work report, secret scan | secret patterns in `scripts/validate-catalog.py:97-107` | M | P1 | todo |
| SV5 | `team-sync` script: `start` (ownership, dedup lookup, register in-progress, marker, context pack), `check`, `finish` (PR lookup, lane file, handoff, Jira comment), `release`, `--reassign`, `--lane fix`; `.sh` and `.ps1` wrappers and tests (C1, A13) | Jira REST calls in `scripts/pipeline/jira-rework-signal.sh:42-56`, ledger in `appian-ba-analysis/tools/ba_state.py` | L | P2 | todo |
| SV6 | Hook file template `templates/code-repo/.github/hooks/team-sync.json` (check its schema against the Copilot CLI docs), the "start first, finish last" rule in `common.instructions.md`, and the push exception from D8 | none | S | P2 | todo |
| SV7 | Required PR check `scripts/check_migration_block.py` plus a workflow template for the code repos: block present, UUIDs in the app's catalog, the diff stays inside the named `app` module (S4) | PR templates in `templates/code-repo/.github/` | M | P2 | todo |
| SV8 | PR event bot in `knab-team-work`: sets `in-review`, `migrated`, `needs-rework` and `accepted` in `migration-map.json`, regenerates `object-index.json`, reads UAT results (S5, C3) | none | L | P2 | todo |
| SV9 | Jira script, with Anton: creates epics, stories and lane sub-tasks from `slices.json`, writes the keys and `syncedHash` back, sets labels from a fixed list, runs the nightly drift check (S3) | none | M–L | P2 | todo |
| SV10 | Slicer skill and agent, with Eduardo: proposes `slices.json` with `SL-` ids, size limits and waves, and uses extra roots (S1, C5) | discovery `object-graph.json` `migrationOrder` (`appian-to-java-angular-migration/references/procedures/discovery.md:115,321`), plan waves (`procedures/plan.md:93`) | L | P2 | todo |
| SV11 | Context-pack generator that writes `scope.md` within a token budget (`slices.json` `limits.maxContextTokens`), and make `context-pack.md` read it first (S2) | `conv-convert-loop/references/context-pack.md` | M | P2 | todo |
| SV12 | Conversion state location: a `stateRoot` setting instead of the hard-coded `.conversion/` (`conv-state.instructions.md:2`, `conv-workflow/SKILL.md:11`, `conv-planning/SKILL.md:185`), and accept `SL-` slice ids (`conv-state.mjs:199` accepts only kebab case) | `conv-state.mjs` accepts any directory | M | P2 | todo |
| SV13 | net-to-java (operating model §10.2): paths relative to the config file instead of one root with no `..`, a CRAP waiver with an approver, a bot-written `stage-status.json` for gates 00, 04 and 06 | `net-to-java-migration` `stage-contract.mjs:33-63`, `headless.md:123-127` | M | P2 (.NET) | todo |
| SV14 | Library version pin: `install-local-assets --ref <tag>`, `agentsVersion` in `.team-work.json`, a `team-sync start` warning when the installed version differs | `library_ref` in `knab-jira-teammate.yml`, `scripts/pipeline/versions.env` (headless only) | M | P2 | todo |
| SV15 | Completeness script per application: final status for every catalog object, scope decisions on unreferenced objects, no open records, R2, R4 and UAT complete; code to code via entry-point enumeration (C4) | none | M | P3 | todo |
| SV16 | Promote lessons: an accepted lesson or bug root cause (`rootCause: agent-library`) becomes a PR to `conv-lessons` `references/seed-lessons.md` in the library | `conv-lessons/SKILL.md:21-23` | S | P3 | todo |
| SV17 | Add the new assets (team-sync, reconciler, slicer) to the role profiles, and add tests for `validate-catalog.py` | `.github/profiles/` | S | as assets land | todo |

### Alen (DevOps): Jenkins, environments, repositories

| # | Work | Base to reuse | Size | Phase | Status |
|---|---|---|---|---|---|
| AL1 | Create `appian-backend` and `appian-frontend` with branch protection, a **merge queue** and required checks; module `CODEOWNERS` with the Java and Angular leads | `devops-engineer` agent, `github-actions-sdlc-pipeline` skill | M | P1 | todo |
| AL2 | Jenkins builds only what changed: build and test the changed modules and their dependents, in both repos | none | M | P1 | todo |
| AL3 | Deploy `main` of both repos to **dev** after each merge, so QA can run R4 parity there | none | M | P1 | todo |
| AL4 | **test (UAT)** environment and the promotion rule: only builds whose components passed R4 on dev are promoted (C6) | none | M | P2 | todo |
| AL5 | Read-only token or GitHub App so the code-repo check can read `knab-team-work`, and the write token for the bot (with Svetlana, SV7/SV8) | `ai-sdlc-security-governance` skill | S | P2 | todo |
| AL6 | Cutover runbook per application for prod, with Eduardo: deployment, rollback, data and open cases at cutover | none | M | P3 | todo |

### Alina, Ievgen: Appian discovery and analysis

| # | Work | Base to reuse | Size | Phase | Status |
|---|---|---|---|---|---|
| AI1 | `catalog.json` generator: UUID, type, name, `owningApp`, `usedBy`, `versionHash` (hash of the object XML), `dependsOn` (A1, B1) | `appian-ba-analysis/tools/inv_parse.py`, `inv_mech` edges, `sourceManifest.json` | M | P1 | todo |
| AI2 | `scope-map.json` generator, with Anton: one walk per entry point, many-to-many, with `external` markers (A2, B6) | liveness roots and reachability in `appian-to-java-angular-migration/references/procedures/discovery.md:187-210`; Portfolio Index UUID matches | M | P1 | todo |
| AI3 | Analyser files named by UUID instead of `analysis/<Name>.json`; `component[]` on discovery and analyser outputs (A3) | UUIDs already present (`procedures/discovery.md:51`, `procedures/analyse.md:44`) | S | P1 | todo |
| AI4 | Give the slicer the ROOT and `extraRoots` from `scope-candidates.json` (timers, web APIs, triggered processes); keep one scope-decision record with `DEFERRED` and `round` (today discovery `scope` and the BA known-issue resolution both hold it) (C5) | `procedures/discovery.md:153-212`; `unreferenced` status (`inv_merge.py:231-234`) | S–M | P2 | todo |
| AI5 | Change mode on the discovery side, so a gap round re-analyses only the impacted objects | discovery recompute (`procedures/discovery.md:109-120`) | M | P3 | todo |

### Anton, Aykui: business analysis

| # | Work | Base to reuse | Size | Phase | Status |
|---|---|---|---|---|---|
| AN1 | **Stories carry `component` and `objects: [uuid]`** in `us-coordinator`, `us-behavior`, `us-data`, `us-integration`, `user-story-prompts.md` and the `index.json` contract (`docs/V3-CONTRACT.md` 2.6). R1 and the QA coverage matrix cannot start without it (A4) | resolve `OBJ-` ids through `sourceManifest.json` | M | **P1** | todo |
| AN2 | Keep Anton's track on `appian-ba-analysis`, not on the migration skill's stage 02 (which reads discovery output and would break the independence of the two analyses); write this into the operating model | `appian-to-java-angular-migration/references/stages.json` stage 02 | S | P1 | todo |
| AN3 | Jira field on known issues, risks and findings, so a record links to the ticket it blocks (A8) | KI registry (`tools/ki_import.py`) | S | P2 | todo |
| AN4 | Registry output to `portfolio/registry/`, and `object_index_build.py` with Eduardo (B4) | UUID matching in `appian-ba-analysis/tools/portfolio_build.py` | M | P2 | todo |
| AN5 | Jira script with Svetlana (SV9): fixed label list, epics per component, stories per slice | none | (in SV9) | P2 | todo |
| AN6 | Adapter between gap records (`DSC-`) and findings (`FND-`), so change mode can process gaps: UUID to `OBJ-`, `routeTo` from owner and type, scoped by component and round (C2) | `agents/shared/change-mode.md`, `tools/inv_change.py` | M | P3 | todo |

### Eduardo, Mindia: architecture

| # | Work | Base to reuse | Size | Phase | Status |
|---|---|---|---|---|---|
| ED1 | Decisions D3, D4, D5 and D7 | none | none | before P1 | todo |
| ED2 | Contract first: `solutions-architect` publishes OpenAPI and a mock per slice; the Angular upstream reads `contract.lock` instead of an approved backend run (`conv-appian-ui-to-angular/references/upstream.md:3-8`) (B5) | Angular mock service (`procedures/angular-generation.md:28`), `procedures/documentation.md:42` | M | P1 | todo |
| ED3 | **Module-per-app layout** for both Appian repos, with the Java and Angular leads (JA1, NG1). The first application creates the structure every later one uses | none | L (shared) | **P1** | todo |
| ED4 | `apps.json` and the waves, and review of the slicer (SV10) | `templates/team-work-repo/portfolio/apps.json` | S | P1–P2 | todo |
| ED5 | Non-functional parity checklist per application, with QA (C8) | none | S | P2 | todo |

### Mindia, Gaziz, Natan: Java

| # | Work | Base to reuse | Size | Phase | Status |
|---|---|---|---|---|---|
| JA1 | Module mode in `conv-target-spring-gradle`: Gradle subproject `apps/<app>/`, Flyway per module `db/migration/<app>/` with timestamp versions (today `V1__init.sql`), ArchUnit test for module boundaries; update `migration.config.json` (one `javaTarget` today) | `conv-target-spring-gradle/assets/settings.gradle.kts` (single root project today) | L | P1 | todo |
| JA2 | PR body and commit trailer rule in `.github/instructions/common/` (migration block, `Refs:` and `Objects:` trailers, branch `PROJ-123/java-...`), referenced by every developer and converter agent | `templates/code-repo/.github/pull_request_template.md`; today conv commits are `convert(<unit>)` on `conv/<slice>` and never pushed (`conv-workflow/references/run-state.md:108-111`) | S | P1 | todo |
| JA3 | Lookup step before converting, in `conv-backend-converter`, `java-developer`, `net-to-java-migration` and `conv-convert-loop`: read `migration-map.json` and the target repo, reuse what exists (B3) | reuse checks in `procedures/java-generation.md:31-33`, `conv-convert-loop/SKILL.md:275-276` | M | P2 | todo |
| JA4 | Fix-lane section in `java-developer`: `lane: fix`, `fixes:`, `reopened` objects, and adding the test that would have caught the bug | `java-developer.agent.md:3,10` already handles bugs | S | P3 | todo |
| JA5 | Semantic duplicate check in `conv-reviewer` and `appian-migration-reviewer`, written to `discrepancies.json` (B7) | `appian-ba-analysis/docs/verification-agent-criteria.md:348-374` | M | P3 | todo |

### Norbert, Stefan: Angular

| # | Work | Base to reuse | Size | Phase | Status |
|---|---|---|---|---|---|
| NG1 | Module mode in `conv-target-angular`: library `projects/<app>/`, routes per feature (today one central `app.routes.ts`, `conv-target-angular/SKILL.md:105`), ESLint or Nx module-boundary rules | `conv-target-angular` scaffold | L | P1 | todo |
| NG2 | Lookup step before converting, in `conv-frontend-converter`, `appian-component-creator`, `appian-interface-converter` and `angular-developer` (B3) | Style Library manifest guard (`appian-component-creator.agent.md:17-23`) | M | P2 | todo |
| NG3 | Maintenance mode and fix lane in `angular-developer` (today it covers Appian migration only, `angular-developer.agent.md:9-11`) | none | S | P3 | todo |

### Oleksii, Oleksandr: QA

| # | Work | Base to reuse | Size | Phase | Status |
|---|---|---|---|---|---|
| QA1 | `component` and `objects[]` on scenarios, and a `coverage-matrix` command that writes `R2-stories-vs-scenarios/coverage-matrix.json` per component. Needs AN1 (A9) | `storyIds` and `inventoryIds` tags (`qa.py:123-146`), `reports/traceability.json` | M | P1 | todo |
| QA2 | QA contract rewording from D9 (`QA-CONTRACT.md`, `execution.md`, `SKILL.md`) | none | S | P1 | todo |
| QA3 | Gate per component: `qa.py release()` keeps only stories of components that are R1 `reconciled` in `component-status.json` (A7). In P1 the app-wide gate is acceptable | BA release gate (`qa.py:58-103`) | M | P2 | todo |
| QA4 | Failures and R3 baseline mismatches go to the shared discrepancy log through SV2 (A10, R3) | `runs/<id>/reconciliation-request.json` (`qa.py:617-628`) | M | P2 | todo |
| QA5 | Parity roll-up per component into `R4-parity/<uuid>.md` and `component-status.json` (A11) | `compare()` per run (`qa.py:212-235`) | M | P2 | todo |
| QA6 | Check the QA lane file owner before work; keep `run.lock` only for crash safety (A13) | `ba_state.py` | S | P2 | todo |
| QA7 | Defect classes from operating model §13.2 (parity, quirk, misinterpretation, missed, environment, change) and the rule that a fix adds or corrects a scenario (C7) | current classes (`execution.md:19-23`) | S–M | P2 | todo |
| QA8 | One `QK-` and `DV-` registry for code to code (today there are three: `quirks.md`, `Q-###`, `DEV-###`), and `needs_human` verify failures logged as discrepancies keyed by unit id | `conv-quality-oracle`, `conv-verify-triage` | M | P2 (.NET) | todo |
| QA9 | UAT record (`UAT/<uuid>.md`) and a command that writes it, dev and test in the environment model, and permission to record a client `accepted` (C6, with Alen AL4) | `environments/example.json` | M | before the first UAT | todo |
| QA10 | Reuse of scenarios for objects owned by a shared application (A12) | none | L | P3 | todo |
| QA11 | Non-functional parity checklist with Eduardo (ED5, C8) | none | (in ED5) | P2 | todo |

---

## 3. Minimum for the P1 pilot

1. Decisions D1 to D8, and D10 (merge the open branches).
2. SV1, SV2, SV3 layer 1, SV4.
3. AI1, AI2, AI3.
4. AN1, AN2.
5. ED2, ED3 with JA1 and NG1.
6. JA2.
7. QA1, QA2.
8. AL1, AL2, AL3.

Everything else in P1 is done by hand: `team-sync` steps, status files, slicing and its review, Jira tickets.
