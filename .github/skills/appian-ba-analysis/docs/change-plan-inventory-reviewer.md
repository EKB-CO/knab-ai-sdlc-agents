# Change plan: evidence-based inventory with an Inventory Reviewer (2026-12-11)

Goal: the highest rationally achievable quality of the inventory: precise, 100% evidence-based documentation of the Appian application's logic. Token and time savings never justify a lower quality of the artefacts.

## Decisions (agreed with the package owner)

| # | Decision |
|---|---|
| D-R1 | **Document, never invent.** Every statement reflects only what the source shows. Meaning is checked from five perspectives: obligations, order, outcomes, actors, intent. A real quote does not make a statement true. |
| D-R2 | **Objective read triggers, not self-graded confidence.** An agent must open the raw source before writing a record when the record is `interpreted`, the dossier or brief shortened the expression, the statement contains any of the five claim types, or the fact spans more than one object. "Not confident" is an extra trigger, never a reason to skip. |
| D-R3 | **Summaries are navigation, never a basis.** Dossiers, briefs and the cross dossier help an agent find its way; no statement rests on a summary alone. |
| D-R4 | **Reading limits.** The source of every object the agent writes records for is read and is not counted. Up to 30 additional source files (referenced rules, constants, objects outside the batch) may be read per batch. |
| D-R5 | **Logic-shaped batches.** Inventory batch = owned objects (one logic unit: a process model with its subprocesses and the interfaces it shows; a record type with its actions and views) plus reference objects (rules, constants, integrations, data stores they call; read, documented by their owner batch). Size by content (dossier token estimate), not object count. |
| D-R6 | **Inventory Reviewer (second reader).** A fresh subagent that did not write the batch checks every record of the batch against the raw source: the full meaning check for interpreted records and business-language text, the mechanical check for observed and derived values. It takes over the checks IV1 to IV13 and the inventory self-check, so inventory checks run in one place. Findings go back to the author for one fix round; the Reviewer checks the fixes; an unfixed finding blocks output with its reason. |
| D-R7 | **RVA story checks are 100% against the source.** Every story statement is checked, from all five perspectives, against the source files named in `sourceManifest.json` (export and MCP raw responses), through the chain story → inventory record → source. RVA batch = one user story plus the inventory records it cites and their source files. |
| D-R8 | **The RVA Inventory Verifier becomes an auditor.** It confirms that the Reviewer ran on every batch with nothing open, re-runs the mechanical scripts, and verifies in full the records no story cites (technical and shared objects). No check is run twice by the same side; every statement gets two independent checks against the source. |
| D-R9 | The single agent gets its `Agent` tool back, used only to start the Reviewer. |

## Work items

| # | File | Change | Status |
|---|---|---|---|
| W1 | `agents/appian-inventory/appian-inventory-reviewer.agent.md` (new) | Reviewer agent: inputs, checks IV1 to IV13 per batch and per application, five-perspective test, result file, fix round | |
| W2 | `agents/appian-inventory/appian-inventory-coordinator.agent.md` | Logic-shaped batches (Phase B), Reviewer after each batch (Phase C), application-level review replacing the self-check (Phase E), read rules | |
| W3 | `agents/appian-inventory/appian-inventory.agent.md` | Read rules, Reviewer step, `Agent` tool back | |
| W4 | `agents/appian-inventory/appian-inventory-analyzer.agent.md`, `subagent-brief.md` | Read triggers, 30 additional files, summaries never a basis, owned/reference objects | |
| W5 | `agents/verification/verification-coordinator.agent.md` | Story batches, the auditor role of the Inventory Verifier | |
| W6 | `agents/verification/correctness-verifier.agent.md` | 100% source checks, five perspectives, export and MCP sources | |
| W7 | `agents/verification/inventory-verifier.agent.md` | Auditor: Reviewer completeness, mechanical re-runs, full check of records no story cites | |
| W8 | `docs/verification-agent-criteria.md` | IV section and sample sizes | |
| W9 | `RUN-SEQUENCE.md`, `docs/run-sequence.json`, `docs/V3-CONTRACT.md`, `README.md` | New step, new agent, file layout | |
| W10 | Tests | `v3_selftest.py` (-E) and `testing/mini/run_all.py` | |

## Progress log

| When | Item | What was done |
|---|---|---|
| 2026-12-11 | plan | Plan written. |
| 2026-12-11 | W4 | Analyzer and subagent brief: "Reading the source" section (dossier is navigation, owned objects read in full, objective read triggers, 30 additional files, five-perspective test on every statement, `work/reads-<batchId>.json`), fix-round section, "as few tool calls as possible" removed. Pre-existing defect fixed: the Analysis, Data and Security subagents had no `Bash`, so they could not run the checker their brief requires; `Glob, Bash` added. Data and Security subagents point to the same read rules and fix round. |
| 2026-12-11 | W1 | New `agents/appian-inventory/appian-inventory-reviewer.agent.md`: batch, cross-cutting, application review and re-check; five-perspective test on every statement; evidence, values, missing logic, ids, issues, basis; application review runs IV1 to IV13 (IV10 stays with the registry and RVA); review files `work/review/review-<batchId|cross|application>.json` with a `checks` block in the RVA's shape; the Reviewer fixes nothing, only the Coordinator sets `accepted`. |
| 2026-12-11 | W2 | Coordinator: rule 15 (sources are the basis, summaries navigation) and new rule 20 (second reader); Phase B logic-shaped batches with owned and reference objects, sized by content, review units in the plan; Phase C review and fix round per batch, open findings resolved by narrowing, a candidate issue or the user, never by keeping the statement; Phase D context rule changed from "read the cross dossier, not the pass files" to "navigate with it, verify against records and source", new step 7 cross-cutting review; Phase E application review replaces the self-check (former items mapped to IV ids). Rule 1: the Reviewer and the RVA check the claim. |
| 2026-12-11 | W3 | Single agent: `Agent` tool back, only for the Reviewer; rule 15 reversed ("never the raw files" became "raw source is the basis"); rule 18 triage sets order and depth, never whether the source is read; 1-in-10 sample dropped (every record is reviewed); rule 20 second reader; batches by logic unit after Pass 1. `agents/shared/change-mode.md` step 7: review of every changed record, then validator, evidence check, application review. |
| 2026-12-11 | W6 | Correctness Verifier: check 4.6 (id kept) now covers every statement, not 3 literals per story: literals, the five perspectives, and the cited inventory record verified too (`routeTo: inventory`); sources are export and MCP raw responses; input is one story batch; result lists `inventoryRecordsVerified`; no file limit; shortfalls are `blocked`, never skipped. |
| 2026-12-11 | W7 | Inventory Verifier becomes the auditor: new check IVR (a review for every batch, cross-cutting and application, nothing open, `accepted` resolutions hold, no clean-reported check that fails on re-run); IV2 every quote by script; IV6 in full for the records no story cites; runs after the Correctness Verifiers. |
| 2026-12-11 | W5 | Verification Coordinator: principle 1 (audits the Reviewer) and new principle 8 (every statement against the source, two independent checks); team table; story batches for correctness, Inventory Verifier after correctness, IV6 set split by logic unit when large; `work/review/` as input. |
| 2026-12-11 | W8 | Criteria: 4.6 rewritten (every statement, five perspectives, export and MCP, cited inventory records); inventory section names the Reviewer and the auditor, new IVR, IV2 every quote, IV6 every record; pass order: Pass 0 audit and mechanical checks, new Pass 4b for records no story cites. |
| 2026-12-11 | W9 | RUN-SEQUENCE (subagents, produces, gate), `run-sequence.json` (Reviewer as subagent, review and reads files, gate), V3-CONTRACT (work layout, gate), README (principle with a link to this plan). |
| 2026-12-11 | W10 | `python -E tools/v3_selftest.py` run by the package owner after all edits (including D-R10 and D-R11): **16 PASS, 0 FAIL, 0 SKIP**; 36 agent files checked (the new Reviewer included), every script named in the agents compiles, `run-sequence.json` paths resolve. The five mini tests the self-test runs (ba_state, ki, xlsx, portfolio, upgrade) passed inside it; the full `testing/mini/run_all.py` was then run by the package owner: **9 of 9 OK** (upgrade, ba_state, ki, xlsx, portfolio, gap fixes, S2 order, change mode, secrets). All work items W1 to W10 are done. |
| 2026-12-11 | D-R10 | **Portfolio Index re-derivation** (cross-application verifier, criteria 5.10): every name-only match and every external system checked in full; UUID matches stay a stratified sample (at least 20 edges or 20%, at least 10 shared assets), because a deterministic script makes systematic errors that a sample finds. |
| 2026-12-11 | D-R11 | **Change-mode re-verification** (`change-mode.md` section 4, Verification Coordinator, RUN-SEQUENCE): in full for the dirty set and for every story that rests on a changed record or source file, computed by the verifier from the story brackets (a story the writer missed is a finding against its trace index); mechanical checks on every story; the 1-in-10 regression sample only for stories where nothing they rest on changed. |
| 2026-12-11 | open | The human manual-review sample (Verification Coordinator Pass 5, gate 4) stays as it is; it is a human step, the package owner decides. |
