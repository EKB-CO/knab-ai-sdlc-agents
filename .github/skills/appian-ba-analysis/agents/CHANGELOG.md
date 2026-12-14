# agents/ changelog (refactoring to the standardized layout, schema 2.2)

## V3: package review and evidence-based inventory with an Inventory Reviewer (2026-12-11)

Full record, decisions D-R1 to D-R11 and a step-by-step log: `docs/change-plan-inventory-reviewer.md`. Open work: `TODO.md`.

- **Package consistency.** Tools that runs need and that had been archived by mistake were restored (`inv_src`, imported by five live tools; `inv_source_detect`, `inv_version_check`, `inv_mcp_reduce`; `inv_diff` and `docs/story-coverage-matrices.xlsx` for the self-test). Unused files moved to `archive/`. Paths fixed after the inventory agents moved to `agents/appian-inventory/`.
- **Inventory Coordinator.** Pass 0 and Pass 2 run before batch planning (new Phase A2). Batches are assembled with `inv_assemble.py` (raw batch files were merged before). `pass0.json` and the Pass 2 file are copied into the assembled folder, which the assembler would otherwise drop. The cross dossier (`inv_dossier_cross.py`) is used for navigation in the cross-cutting passes. Phases F and G in the right order.
- **One size rule and one batch size** in every file: up to 100 objects and up to 5 batches, single agent; above, Coordinator with subagents; 15 to 30 objects per batch, shaped by logic unit (owned and reference objects), sized by content.
- **Document, never invent.** Statements rest on the raw source, never on summaries. The source is read on objective triggers, not on self-graded confidence. Up to 30 additional files per batch. Every statement is checked from five perspectives: obligations, order, outcomes, actors, intent.
- **New `appian-inventory/appian-inventory-reviewer.agent.md`.** A fresh second reader checks every record of every batch, the cross-cutting passes and the application against the raw source, and runs IV1 to IV13. The application review replaces the self-check. No output while a finding is open.
- **RVA.** Correctness check 4.6 covers every story statement, against export and MCP sources, and the inventory records behind it. The Inventory Verifier is now an auditor (new check IVR) and fully checks the records no story cites. Portfolio Index: every name-only match is checked. Change mode: every story that rests on a changed record or source file is re-verified in full.
- **Single logging system.** `ba_state.py` (`run-log.jsonl`, `state.json`); `inv_log.py` archived; `run.json` stays the run report.
- **Change mode** uses `inv_change.py` (plan, baseline, apply-check), and every changed record is reviewed.
- **Evidence gate.** Zero ERROR in `evidence-check.json` before output (the script exits 0 even with errors).
- **Fixes.** The Analysis, Data and Security subagents got `Bash` to run their checker. The single agent's write boundary now names the project folders, not `testing/<APP>/`. The real-application checklist is in V3 terms and no longer "superseded". Target technology removed from the story agents ("back-end Java developer"). The target-hints README gives the V3 overlay path.
- **Tests.** `python -E tools/v3_selftest.py`: 16 PASS. `python -I testing/mini/run_all.py`: 9 of 9 OK. Agent behaviour is not tested by these; a pilot run on a sample application is the next step (`TODO.md`).

## V3: registry and project fixes from the independent review (2026-12-11, worker W-registry-fixes)

- **Lock inheritance (C1):** `ba_state.py init` takes `registry/run.lock`, and the next scripts were refused by their own run's lock. `ki_import.py`, `ki_groups.py add|add-member|close` and `portfolio_build.py` now accept `--run-id` or `BA_RUN_ID` and re-enter the lock of the same run without releasing it; a lock of another run is still refused. New test T18 (`testing/mini/test_s2_order.py`) runs the documented S0 and S2 order.
- **Import report (I1, I9):** `ki_import.py` records the `inventoryHash` and `changedCodes` (`added`, `updated`, `closed`, `reopened`, `groupsChanged`) in `import-report.json`, `issue-map.json` and the registry `importLog`; `change-mode.md` section 3 uses them for the dirty set; freshness is a hash comparison (`ba_project.py fresh`), no timestamps.
- **Owner (I2):** `owner` belongs to the registry after the first import and is never overwritten.
- **Guards (I3):** the import needs a passed `work/quality-gate.json` (`--force-gate`), refuses duplicate or unlisted appCodes (`project.json`), refuses to close more than 30% of an application's open issues (`--force-close`), and gives a reopened issue back its earlier status.
- **`tools/ba_project.py` (I10):** `init`, `check` (S0 gate), `handoff` (G6), `loop` (counter and `maxVerificationLoops`), `fresh`.
- **Paths (I8):** registry and project paths in `RUN-SEQUENCE.md`, the coordinator and the monolith are written as `<PROJECT>/...` and `<APP_DIR>/...`.
- **`ki_groups.py add-member`;** the "merge the groups" message now says to close the duplicate group and add one new group.

## V3: final fixes (2026-12-11, worker W-final-fixes)

- **Handoff owner:** the Inventory Coordinator writes the `inventory`, `sourceManifest`, `registry` and `portfolioIndex` keys of `handoff.json` once, as Phase G6 (monolith lists it too); `RUN-SEQUENCE.md`, `docs/run-sequence.json` and `docs/V3-CONTRACT.md` 2.6 agree.
- **`verification/sample.json`:** added to the contract layout (1.1) with its shape (2.6); the Verification Coordinator points to it.
- **Object Totals band exemption:** documented in `outputs/xlsx-layout.md` (one-line legend note instead of a basis band); `tools/v3_selftest.py` T4 honours it.
- **Wording:** `--source-root` / `--mcp-root` for the upgrade script, self-check item 4 computed by `inv_validate.py` and item 7 "not applicable at inventory level (Phase G3)", IV7 scan excludes candidate issues and risks and applies Appian terms to story bodies only (agent file and criteria).
- **Export folders:** the coordinator names `<export root>` (`inv_source_detect.py`, `inv_capture.py`) and `<export app>` = `<export root>/app` (`inv_parse.py`, `inv_detect.py`, `inv_brief.py`, `inv_candidates.py`).
- **Phase G order:** G4 Portfolio Index before G5 registry workbook (the workbook reads `portfolio-links.json`); G6 handoff; renumbered in agent files, run sequence, JSON twin and contract.
- **Mini tests:** `testing/mini/run_all.py` runs `test_gap_fixes.py` (T15) (it already did when this worker checked).

## V3: run sequence, README and mini tests (2026-12-11, worker W-workflow-qa)

- New `RUN-SEQUENCE.md` and `docs/run-sequence.json` (Inventory, Phase G, Story Writer, RVA, loop, sample, release), `README.md`, `tools/v3_selftest.py` (T1 to T14, writes `docs/V3-mini-test-report.md`). No agent file changed.

## V3: story writers, verification agents and criteria (2026-12-11, worker W-story-verification-agents)

Implements `docs/V3-CONTRACT.md` for the story and verification files. No tool, schema or inventory agent file was touched here.

- **Story agents** (`us-coordinator`, `us-behavior`, `us-data`, `us-integration`, `user-story-prompts.md`): read inventory 3.0, `issue-map.json` and the registry; cite only imported `KI-` codes (a group once), never temporary ids; section "Preserved legacy behavior" is now "Legacy defects" (Legacy Defects only), "Open questions" lists open Open Questions and Defect Candidates by type; persona fallback `PER-USER`/`PER-SYSTEM` with the remark and the persona issue; coverage rule with the "Technical and shared objects" appendix replaces the disposition filter; PII, `testHint`, risk, confidence and the `integrations` register removed; test basis cited from the stored register; `ba_state.py` for state; output views `<APP>-open-questions.md` and `<APP>-legacy-defects.md` are generated from the registry.
- **Verification agents**: handoff and findings per contract 2.6; manifest keyed by uuid; story-confidence working rule uses the `basis` tag; inventory verifier gains IV11 to IV13; consistency verifier gains 3.11; cross-application verifier reads `portfolio-links.json` and verifies only; matrix regeneration by `build_stack_matrix.py`.
- **`docs/verification-agent-criteria.md`**: 2.1 rewritten (coverage rule), new 3.11, IV11 (schema 3.0 conformity, no registry codes in an inventory), IV12 (basis and evidence), IV13 (persona fallback); **49 checks in all** (36 in dimensions 1 to 5, 13 inventory checks). Old checklists carry a V3 note.

## V3: inventory agents, passes and shared contracts (2026-12-11, worker W-inventory-agents)

Implements `docs/V3-CONTRACT.md` and decisions D29 to D44 (`docs/ba-agents-audit-and-plan.md`, section 16) for the inventory side. No `tools/`, story or verification file was touched here; scripts are named as in contract section 4 and each fallback is by hand.

- **Inventory coordinator, monolith, analyzer, data, security, brief**: schema 3.0; no assessment (memo "assessment logic will be added after human review; I am running without this logic" at the start, in `sourceRun.limitations` and in the report); Pass 8 now records **risk observations** (`candidateRisks`, no rating), Pass 8b `testInputs`; `candidateIssues` (Open Question, Defect Candidate, `category`, temporary ids `Q-`/`LD-`) and `candidateRisks` (`R-`) replace `openQuestions`, `legacyDefects` and `risks`; no `confidence`, `containsPII`/`pii`, `testHint`, `scopeDecision`, `disposition`, `operations`, `observables`, `integrations`, `qualityGate` in the inventory; two-level `basis` tag; personas only from observed groups and roles with the `PER-USER`/`PER-SYSTEM` fallback and one candidate issue per application; one candidate issue per unreferenced object; `getObjectSecurity` always called on MCP runs; folder layout, `ba_state.py` calls and `work/quality-gate.json` per the contract; project-level Phase G calls `ki_import.py`, `ki_similarity.py`, `ki_groups.py`, `ki_to_xlsx.py`, `portfolio_build.py`, `portfolio_to_xlsx.py`. Duplicate source-priority item removed from the monolith.
- **Pass guides**: Pass 0 to 2 (`appCode`, derived `status`, `counts`, `locationRef` and `occurrences`, manifest instead of `source.file`), Pass 3 (observed personas, capability anchors, test inputs, candidate issues for defects, execution patterns with explanation and evidence, couplings without risk), Pass 4 to 7 (no PII flag, MCP DB tables, `externalInterfaces` with integrations merged in, operations moved to execution patterns, Pass 7 is configuration only), Pass 8 to 9 rewritten (the rubric is in `docs/assessment-methodology-for-review.md`, on hold).
- **Shared contracts**: `known-issue-handling.md` (candidate issues and issue-map replace the transition section, Risk Register section 13, category field, registry workbook with the Risk Register, `Groups`, `Applications`, `Portfolio links`, import and Portfolio Index scripts named); `change-mode.md` (finding shape of contract 2.6, `routeTo` may be `ba`, register-neutral changeset); `run-state-and-logging.md` (`ba_state.py` replaces the "script to build" section; run id, unit id and lock formats).
- **Optional and outputs**: `report-structure.md` aligned (no complexity, priority or risk rating), target-hints pass and README carry `needsOptimisticLocking`.

## Known Issue groups, project-level registry, Portfolio Index (2026-12-10)

No inventory schema, JSON or Excel structure, no `tools/` file and no story agent file was changed. Plan and reasons: `docs/ba-agents-audit-and-plan.md`, section 15. This **supersedes** the consolidation (merge) wording of the 2026-12-03 / 2026-12-04 entry below.

- **`agents/shared/known-issue-handling.md`** rewritten: three types (Open Question, Defect Candidate, Legacy Defect); similar issues are linked in groups (`GR-SIM`, `GR-BLK`, `GR-CAU`, `GR-LNK`), never merged; one project-level registry; final `KI-xxx` codes from one import step; the Portfolio Index; the registry workbook specification.
- **Inventory coordinator and monolith**: Phase D2 is issue preparation (no merge); new project-level Phase G (registry import, grouping, Portfolio Index). **Analyzer and brief**: one record per instance, temporary local ids. **Change mode and run state**: group changes, project lock and project-level units.
- **Verification**: the cross-application verifier verifies the Portfolio Index and builds nothing; new checks 3.10, 5.10, IV9, IV10 (45 checks in all).

## BA agents audit, first application (2026-12-03 / 2026-12-04)

No inventory schema, JSON or Excel structure was changed. Plan and reasons: `docs/ba-agents-audit-and-plan.md`, sections 13 and 14.

- **New shared contracts** (`agents/shared/`): `run-state-and-logging.md` (state, resume, log), `change-mode.md` (findings, change plan, patch-merge, dirty set), `known-issue-handling.md` (neutral shared copy of the Known Issue model).
- **Inventory coordinator**: resume phase, state units, consolidation phase (80% similarity), inventory self-check, change mode; MCP tool line fixed; version-check script named. **Monolith**: source order now export first, MCP enrichment second (as the coordinator); shared contracts referenced. **Analyzer, brief, data, security subagents**: one question per instance (consolidation merges), atomic output, change plan in the dossier.
- **Story Writer**: size S or M by counts, no trimming; closing brackets of object types and inner codes; `<APP>` prefix; frozen epic numbers; resume, index, trace index and change mode; the open-issues block replaced by a pointer to the shared file; sample names removed from all story agents.
- **Verification**: new coordinator and five verifiers in `agents/verification/`, stack plug-in `stacks/appian/` (coverage matrix generated from the workbook, `stack.md`). `docs/verification-agent-criteria.md` gains checks 3.9, 4.6, 5.7 to 5.9 and inventory checks IV1 to IV8.

## Phase 1+2 refactoring (2026-12-02): Coordinator + subagents split, capture unification, detection improvements

### New agent files
- `appian-inventory-coordinator.agent.md`: Coordinator agent — source detection, capture orchestration, batch planning, subagent spawning, cross-cutting passes (0, 2, 3 cross-cutting, 7, 8, 8b, 9), merge, validation, output.
- `appian-inventory-analyzer.agent.md`: Analysis Subagent — per-batch object analysis (passes 1, 3, 3b, 3c, 3d, 3e, and for smaller apps 4, 5, 6). Contract is the same as the existing subagent-brief.
- `appian-inventory-data.agent.md`: Data Subagent — data model and integration analysis (passes 4, 5) for applications over 200 objects. Optional; smaller apps use the Analysis Subagent.
- `appian-inventory-security.agent.md`: Security Subagent — security matrix and group usage (pass 6) for applications over 200 objects. Optional; smaller apps use the Analysis Subagent.

### New tools
- `tools/inv_source_detect.py`: Auto-detects export folder (Appian version, object count, extra dirs), MCP server, and out-of-package files. Handles nested SSDM-style export structures.
- `tools/inv_capture.py`: Unified capture entry point. Runs source detection, export parse or MCP fetch, detect, brief, and candidates in one command.
- `tools/inv_log.py`: Structured run logging — step timings, batch summaries, decisions, limitations.

### Tool improvements
- `tools/mcp_plan.py`: Call-skipping rules — skips getConstant when list value is sufficient, skips listProcessModelNodes when getProcessModel is expected to succeed. ~15-25% fewer MCP calls.
- `tools/mcp_fetch.py`: Added `--skip-events-no-config` flag.
- `tools/inv_parse.py`: Writes `sourceManifest.json` mapping every object to its raw source file paths.
- `tools/inv_mcp_normalize.py`: Writes `sourceManifest.json` mapping every object to its raw MCP response files.
- `tools/inv_detect.py`: New detector families — timer boundaries on process nodes, implicit rule calls (record views calling a single rule without arguments), dashboard detection (interfaces with no inputs). Also infers rule type (interface vs expressionRule) deterministically via SAIL layout-function scanning.
- `tools/inv_brief.py`: Added `sourceTokens` field to each brief (rough estimate: chars/4) for LLM token budgeting.
- `tools/inv_candidates.py`: Added `--capture` flag for MCP capture mode (stub in Phase 1; full capture-mode detection is Phase 2).

### Original changelog entries

## New files
- `appian-inventory/optional/target-hints/README.md`: states the folder is optional and outside the core logic; documents the overlay file `target-hints.json`.
- `appian-inventory/optional/target-hints/pass-8t-target-hints.md`: optional pass writing the overlay. Why: stack hints must not live in the core inventory.
- `appian-inventory/schema/target-hints.schema.json`: JSON Schema of the overlay.
- `CHANGELOG.md`: this file.

## Moved
- `catalogs/java-mapping.md` to `optional/target-hints/java-mapping.md`; complexity and disposition rubric removed from it (now neutral, in the Pass 8 file); state-machine, security and money hints added to it.

## appian-inventory.agent.md
- Frontmatter: explicit `tools:` allowlist (Read, Write, Edit, Glob, Grep, Bash, PowerShell + the 70 read-only `mcp__appian__get*/list*` names from `docs/mcp/read-only-allowlist.txt`). Description made neutral.
- Role: no stack named; one pointer to the optional folder.
- New rule 13 (read-only; forbidden MCP write/execute names; needed fact becomes an open question) and rule 14 (technology-neutral, placeholders only).
- "Inputs and source priority": MCP primary; export secondary; newer application wins, older specifics kept and labelled legacy; provenance fields `source.origin`, `source.appianVersion`, `sourceRun.legacyNotes`.
- Pass 8 renamed to assessment (`objects[].assessment`); optional Pass 8t listed.
- Tools paragraph replaced by a tool-neutral pipeline (parse, candidates, merge of `parsed.json` with agent-authored `work/pass*.json`, subtypes, validate, report, xlsx, upgrade) pointing to `tools/README.md`. Fixes the stale "build_inventory.py merges pass files" statement.
- Paths moved to the new layout (`agents/`, `tools/`, `docs/`, `testing/<APP>/{export,inventory,work}`); `.github/` removed.
- Kept the "UI baseline not captured" limitation visible (Working style); no UI work added.

## Schema (inventory-schema.md, inventory.schema.json) 2.1 to 2.2
- `objects[].target` renamed `assessment {disposition, complexity, drivers}`; `hint`, `component` removed.
- Removed from core: `dataModel[].fields[].postgresType`, `stateModels[].targetHint`, `configuration[].targetHint`, `plugins[].replacementHint` (moved to the overlay). `needsOptimisticLocking` kept (neutral concurrency flag).
- Added `objects[].source.origin`, `objects[].source.appianVersion`, `sourceRun.legacyNotes`.
- Type enum extended with `user` and `testCase`; the type registry `docs/dictionary/type-registry.json` is declared the source of truth.
- Documented the overlay, provenance rules and new cross-checks. The JSON Schema `required` list now has `assessment` instead of `target`.

## Catalogs
- `object-types.md`: registry note; MCP-first source order; `user` and `testCase` rows; stack words (JPA, PostgreSQL) and the reference-export name removed.
- `equivalence-traps.md`: neutral wording for 21.4 vs older apps, constants and money; no stack words.

## Passes
- `pass-0-2`: provenance and source-priority paragraph (legacy labelling), MCP-first object list, read-only reminder.
- `pass-3-logic.md`: example rule uses placeholders; "Target hint" for state machines replaced by a neutral concurrency need; MCP-first and read-only note.
- `pass-4-7`: MCP-first sources; no PostgreSQL, Entra ID or Java replacement wording.
- `pass-8-9-target-tests-gate.md` (file name kept because `tools/inv_validate.py` looks it up by name): neutral assessment rubric (S/M/L/XL by evidence), gate checklist adjusted (no target hint, provenance, legacy labelling).

## Outputs
- `report-structure.md`: Java mapping removed; optional section 10 "Target hints"; provenance mentioned.
- `xlsx-layout.md`: target hint, PostgreSQL type and replacement hint columns removed; origin and version added; optional `Target Hints` sheet.

## user-stories/user-story-prompts.md
- Schema 2.2, read-only MCP, `docs/dictionary` and `docs/mcp` paths (no `docs/testing`); sample-application, cloud-provider and `target.hint` examples replaced by neutral wording; `java_type` and `migration_note` marked as not for stories.

## Script capture, subagents, real-application checks (2026-11-23)
- `appian-inventory.agent.md`: rule 15 (Python captures, the model analyses), rule 16 (subagents for applications above 100 objects or more than 5 batches), rule 17 (check the real application against `docs/real-app-verification-checklist.md`; plain-text secrets are a security finding). Tool list gains `Agent` (subagents inherit the read-only rule). Batch protocol gains the subagent contract (shared ID map first, one subagent per batch, disk is the handoff, cross-cutting passes stay with the main agent). Working style: ask the owner for the significant languages on a real application.
- New tools: `tools/mcp_fetch.py` (GET-only raw capture), `tools/inv_mcp_reduce.py` (lossless reduce; identical-in-all-locales maps stored once). `inv_mcp_normalize.py` reads the compact locale form.
- New doc: `docs/real-app-verification-checklist.md` (17 items to confirm on the first real application).
- Proven on a 40-call slice: normaliser output from script-fetched, reduced data equals the output from model-copied data.
- Pre-draft tooling: `tools/inv_detect.py`, `tools/inv_brief.py`, `tools/inv_detect_eval.py`, `tools/inv_src.py`; agent rule 18; evaluation in `testing/DETECTOR-EVALUATION.md`. Rule 15 and the Inputs section now say: the MCP is the source of truth, a Python script is the recommended access path, and the user is asked before any MCP access and before any model-driven MCP calls (with a token estimate).
- `inventory-report.md` removed from the agent's outputs (redundant with `inventory.json` and `inventory.xlsx`). `tools/build_report.py` and `outputs/report-structure.md` stay as optional, marked as such.
