# inventory.xlsx layout (schema 3.0)

`tools/inventory_to_xlsx.py` generates the workbook **from `inventory.json`**. Never type Excel content by hand. The workbook is a **read-only view** for people; the QA Orchestrator and other agents read the JSON. It holds no sign-off, scope or review columns: the inventory carries no human decisions (decision Q1/Q4, 2026-12-11).

## General rules for every sheet

- **Basis band.** Row 1 of every data sheet is the *basis band*: above each column header, one cell with the basis of that column (`Observed`, `Derived`, `Interpreted`, `Mixed`) taken from `agents/appian-inventory/schema/field-basis.json`, coloured: Observed green (`#C6EFCE`), Derived blue (`#DDEBF7`), Interpreted orange (`#FCE4D6`), Mixed lilac (`#E4DFEC`). Row 2 is the header (bold, fill, frozen with the band and the first column), row 3 onward is data. A column with no entry in `field-basis.json` has an empty band cell and is reported as a warning by the generator. `README` carries the legend.
- **Multi-block sheets (no band).** `Object Totals` holds several stacked blocks, each with its own header row, so a single band row does not fit. Every value on it is **Derived** (counts from `tools/inv_subtypes.py`). Instead of the band, row 2 carries a one-line legend note stating that the counts are derived; the rest of the sheet follows the header rules above. The self-test (`tools/v3_selftest.py`, T4) accepts this exemption only for sheets named here.
- **Record-level basis.** Sheets whose register has a record-level `basis` (`State Machines`, `Journeys`, `Execution Patterns`, `Security`, `Test Basis`, `Candidate Issues`, `Candidate Risks`) show it as the last column `Basis` and colour that cell by its value.
- Autofilter on the header row, sensible column widths, wrapped long-text columns, hyperlinks from object ids to the `Objects` sheet, conditional formatting for `Blocker = Yes` (red) and `Defect Candidate` (amber). Dropdowns only for fixed enumerations that a reader may filter by; no review dropdowns.
- Each sheet shows `schemaVersion`, run date and the application code in the README only.

## Sheets

| Sheet | Content | Audience |
|---|---|---|
| `README` | Purpose, how to read the workbook, the basis legend, source run info (including `limitations` and `upgradedFrom` if any), what is not in the workbook (no assessment, no PII, no registry) | All |
| `Summary` | Counts per type, status (`active` / `unreferenced`), registers, candidate issues by type and source, and the validator and self-check result from `work/quality-gate.json`. No complexity, disposition or risk figures | DM, BA |
| `Objects` | One row per object: ID, name, type, **subtype**, **counts** (nodes, pages, fields, rule inputs, fan-in, fan-out), folder, capability, purpose (with `basis` and `evidence` columns when interpreted), status, env-specific, precedents/dependents, **origin**, **Appian version**, **version id** | Architect, DM |
| `Object Totals` | Concise totals per **site** (pages by page type), **record type** (fields, relationships, views, actions) and **process model** (nodes by kind, flows, lanes, variables, timers, assignee groups), each block with a total row; plus subtypes by object type. Counts from `tools/inv_subtypes.py`; what the parser does not read is noted under the block | Architect, DM |
| `Dependencies` | From, to, kind, **location reference**, occurrences, plus unresolved references (uuid, found in, probable type, reason) | Architect |
| `Journeys` | Journey ID, step, actor, action, objects, outcome, basis | BA |
| `Business Rules` | BR ID, statement, type, values, objects, location, evidence, capability | BA, Tester |
| `State Machines` | One row per transition: SM ID, machine, from, to, trigger, guard, actor, location, test covered, problems (issue ids), basis | Architect, BA, Tester |
| `Candidate Issues` | One row per candidate issue (Open Question and Defect Candidate in one sheet): temporary id, type, source, owner, blocker, description, evidence, objects, category, basis. The final `KI-` codes appear only in the registry workbook | BA, DM |
| `Candidate Risks` | Temporary id, description, evidence, objects, related candidate issues, source, basis. No rating | BA, DM |
| `Execution Patterns` | EP ID, kind (including alert, notification, archiving, SLA, export, audit, platform), where, driver, bound, side effects, termination, explanation, evidence, candidate ID, basis | Architect, Tester, Ops |
| `Interface Flow` | One row per upstream / downstream / inner edge: screen, direction, kind, target, trigger, location; plus the rule-input contract | Architect, BA, Tester |
| `Couplings` | CP ID, medium, name, writers, readers | Architect |
| `External Interfaces` | EI ID, locality (external / database / internal), direction, counterpart, protocol, auth, env-specific, trigger, data, error handling, consumer known? | Architect, Ops |
| `Processes` | Per process model: trigger, lanes, nodes by type, user tasks + assignees, timers, subprocesses, data writes, integrations | BA, Architect |
| `Process Nodes` | One row per node: type, lane, assignees, task form, expressions, output mappings, flows | Architect |
| `Data Model` | CDT, entity, table, record field mapping, source column type, key, issues. **No PII column** | Architect |
| `Plugins` | Plugin id, name, version, used by | Architect, Ops |
| `Security` | Persona x action matrix (with the generic USER and SYSTEM personas and their remark when persona data is missing), enforced-by objects, basis; group usage | Architect, Security, Tester |
| `Config` | Environment-specific values (masked) | Ops, Architect |
| `Test Basis` | TB ID, covers (linked), precondition, input, expected legacy result, how to observe, basis. **No priority** | Tester, QA Orchestrator view |
| `Traceability` | One row per object / rule / transition / pattern / candidate issue / interface with the IDs it links to, and whether a test basis entry covers it | Tester, DM |
| `Target Hints` (**OPTIONAL**) | Created only when `target-hints.json` exists (`optional/target-hints/`): object hint and component, data-type column type, state-model, configuration and plugin hints, each keyed by ID or name. Omitted by default; the other sheets carry no hint columns | Architect |

**Removed from 2.2:** `Scope & Review`, `Risks`, `Legacy Defects`, `Open Questions` (replaced by `Candidate Issues` and `Candidate Risks`), `Config & Ops` (operations are `Execution Patterns` now), `Integrations & Plugins` (integrations are in `External Interfaces`), and every `Reviewer comment` and `Review status` column.

## Registry workbook (project level, not this file)

`registry/known-issues.xlsx` and `registry/portfolio-index.xlsx` are specified in `agents/shared/known-issue-handling.md` (sections 10 and 11) and `docs/V3-CONTRACT.md` (sections 2.2 and 2.3); they follow the same basis-band convention where a field has a basis.
