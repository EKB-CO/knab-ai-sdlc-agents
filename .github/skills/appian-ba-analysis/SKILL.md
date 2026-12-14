---
name: appian-ba-analysis
description: Analyse an Appian application before migration - technology-neutral inventory (schema 3.0, from export and/or read-only MCP), project Known Issue registry and Portfolio Index, user stories (types A-D) and independent requirements verification (RVA), with deterministic Python tools, schemas and run state/resume. Use for inventory, story creation and verification of Appian apps to be migrated to Java + Angular. Interactive only.
---

# Appian BA analysis (inventory, user stories, verification)

Business-analysis pipeline that documents an Appian application **as it is**, so a later migration
(`appian-to-java-angular-migration`) and its documentation and test verification
phases start from an evidenced baseline. It is **not part of headless runs**; the team uses the
agents interactively. No assessment is computed (complexity, priority, risk, disposition,
confidence) and no target stack is recommended; optional target hints stay in a separate overlay.

## Framework root

This skill folder **is** the framework root. Paths in the bundled role files (`agents/...`,
`tools/...`, `docs/...`, `RUN-SEQUENCE.md`) are relative to it, and scripts run with it as the
working directory. Installed location: `~/.copilot/skills/appian-ba-analysis` (user scope) or
`<repo>/.github/skills/appian-ba-analysis` (repository scope). Run output never goes here: it is
written to a separate `<PROJECT>/` folder (`docs/V3-CONTRACT.md` section 1.1).

## Entry agents (flat, Copilot-native, in `.github/agents`)

| Step | Agent | Role file in this skill |
|---|---|---|
| 1 Inventory, up to 100 objects and 5 batches | `appian-inventory` | `agents/appian-inventory/appian-inventory.agent.md` |
| 1 Inventory, larger apps; also Phase G (registry, grouping, Portfolio Index) | `appian-inventory-coordinator` | `agents/appian-inventory/appian-inventory-coordinator.agent.md` |
| 2 User stories | `appian-stories-coordinator` | `agents/user-stories/us-coordinator.agent.md` |
| 3 Verification (RVA) | `appian-verification-coordinator` | `agents/verification/verification-coordinator.agent.md` |

Subagents (started by the coordinators, listed in their `agents:` front matter):
`appian-inventory-analyzer|data|security|reviewer`, `appian-stories-behavior|data|integration`,
`appian-verify-inventory|correctness|consistency|structure|cross-application`. Each maps to the
role file of the same topic under `agents/` (for example `appian-verify-correctness` ->
`agents/verification/correctness-verifier.agent.md`). The role files keep their original names
and wording, so references inside them such as `appian-inventory-reviewer.agent.md` resolve to
the Copilot agent of the matching name above.

The `tools:` lists in the role files' own front matter are Claude Code style and are **ignored**;
the flat agent files carry the authoritative Copilot tool lists. Where a role file says to start
a subagent with the `Agent` tool, use the host's subagent delegation. If the client cannot
delegate, run the role file's work in a fresh context yourself and keep the writer and reviewer
separate (a writer never reviews its own output).

## Run order

`RUN-SEQUENCE.md` (twin: `docs/run-sequence.json`) is the executable order: S0 project init ->
S1 inventory per application -> S2 Phase G once per project -> S3 stories per application ->
S4 RVA per application -> S5 cross-application pass -> S6 gate and loop on findings (max 3) ->
S7 manual quality sample -> S8 release to QA. Stories cite only imported `KI-` codes, so Phase G
must precede them. Start with `tools/ba_project.py init` and `check`.

## Rules to keep

- Read `docs/V3-CONTRACT.md` first (authoritative), `agents/shared/run-state-and-logging.md`
  (resume via `state.json`, `tools/ba_state.py`) and, for routed findings,
  `agents/shared/change-mode.md`.
- Appian access is read-only and limited to `docs/mcp/read-only-allowlist.txt`. Documents' content,
  record rows, group membership and live process/task data are never fetched. Subagents get no MCP.
- Inventories hold temporary issue ids (`Q-`, `LD-`, `R-`), never `KI-`/`GR-`/`RK-`; the registry owns those.
- Document, never invent; every statement is checked twice against the raw source
  (`work/sourceManifest.json`), not against summaries.
- Never commit run output, exports, MCP raw responses or credentials.

## Python tools

Standard library only, Python 3.9+, except the Excel scripts (`inventory_to_xlsx.py`,
`ki_to_xlsx.py`, `portfolio_to_xlsx.py`, `build_stack_matrix.py`, `v3_selftest.py`), which need
`openpyxl` and `XlsxWriter`. Run standard tools as `python -I tools/<script>.py` and Excel tools as
`python -E tools/<script>.py` (`py -3` on Windows if only the launcher is on `PATH`). Exit 0 = ok,
1 = failing findings (step not done), 2 = usage. `tools/README.md` lists every script. Self-test:
`python -E tools/v3_selftest.py --no-report` (the sample inputs under `testing/` are not bundled,
so those tests skip; a SKIP is not a pass).
`mcp_fetch.py` needs the vendor Appian MCP package, which is **not** bundled: install it from Appian.

## Provenance and status

Imported unchanged from the Appian analysis package V3.0 (`README.md`, `FRAMEWORK-NOTES.md` is its
`copilot-instructions.md`; its `TODO.md` backlog and test samples were not imported). Status
there: built and mini-tested on copies of two samples, **not yet run on real data**. Treat the
first real-application run as the real test, and record decisions in `docs/V3-open-points.md`.
Library-side changes to this bundle should stay in step with that package so updates can be diffed.

## Relation to the migration pipeline

Deliberately independent of `appian-to-java-angular-migration` and its `appian-discovery`,
`appian-analyser`, `business-analyst` and `appian-migration-reviewer` agents: both analyse the same
source to give the team different angles. No shared artifacts and no stage-contract changes; compare
the results by hand. Inventory, registry and stories also serve the later documentation and
test-verification phases.
