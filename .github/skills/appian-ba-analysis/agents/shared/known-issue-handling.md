# Known Issues: model and treatment (neutral shared copy)

One copy for all BA agents. It replaces the per-agent copies of the open-issues text. Principle first: **we fix nothing during migration.** The source behavior, defects included, is reproduced as it is. A Known Issue records what we do not know or suspect or know to be wrong; it never authorizes a change of behavior.

Revised 2026-12-10: three types (Open Question, Defect Candidate, Legacy Defect); similar issues are **linked in groups, never merged**; the registry is **one document for the whole project**; final codes are allocated by one import step. Revised 2026-12-11 (V3): the inventory carries `candidateIssues` and `candidateRisks` with temporary ids; the registry also holds the **Risk Register**; the defect `category` is kept; the scripts named below exist in `tools/`. The reasons are in `archive/docs/ba-agents-audit-and-plan.md`, sections 10, 15 and 16; the exact shapes are in `docs/V3-CONTRACT.md` section 2.

## 1. One concept, one name, one code

Everything we do not know, are unsure about, suspect or know to be wrong in the source is a **Known Issue**, kept in the **Registry of Known Issues**, code `KI-xxx`. A Known Issue has one of three **types** (section 2). The register in the registry is called `knownIssues`; in an inventory the same records are `candidateIssues` until imported.

`NOT IN SOURCE` and `UNKNOWN` are words in running text that say "we lack this information". They are not categories, and each one **carries the code** of its Known Issue: `Timeout: NOT IN SOURCE (KI-045)`. A fact the source shows to be absent ("the form has no cancel button") is a fact, not a gap; it gets no code.

### Candidate issues in the inventory (schema 3.0)

The inventory of an application carries **candidate issues** (`candidateIssues`, one record per instance) and **candidate risks** (`candidateRisks`) with **temporary local ids**: `Q-A01` (Open Question), `LD-A01` (Defect Candidate), `R-A01` (risk), or `Q-001` / `LD-001` after the Coordinator made them unique. They are unique inside one application and are **never cited by a story** until the registry import has allocated a `KI-xxx` (or `RK-xxx`) code (section 9). **No inventory ever holds a `KI-`, `GR-` or `RK-` code.** The registry import writes the mapping to `apps/<APP>/inventory/issue-map.json`; story writers, test consumers and verifiers translate temporary ids through it, and a temporary id with no mapping is "not imported yet".

| In the inventory | Known Issue meaning |
|---|---|
| `candidateIssues` record with prefix `Q-` | type **Open Question** |
| `candidateIssues` record with prefix `LD-` (an agent-written suspected defect) | type **Defect Candidate**, source `suspicious-behavior` |
| a defect the BusinessOwner confirmed | type **Legacy Defect**, status Closed. Only a person records this, **in the registry**, with name and date; an agent never writes one |
| `blocker: true` | `blocker: Yes` |
| story section "Preserved legacy behavior" | became "Legacy defects" and lists Legacy Defects only |
| story section "Open questions" | lists every Open Question and Defect Candidate that is not closed, labelled by type |

Older files (schema 2.2) carried `openQuestions` and `legacyDefects`. `tools/upgrade_inventory_v3_0.py <inventory> <outdir> --app-code <APP> [--source-root <export root>] [--mcp-root <MCP raw dir>]` converts them to `candidateIssues` with the same temporary ids; it never creates a Legacy Defect. Give `--source-root` / `--mcp-root` so the source manifest gets its roots and file hashes; without them the roots stay empty and every gap is a report warning.

## 2. Types

| Type | Meaning | Path |
|---|---|---|
| **Open Question** | We lack information or a decision. Something is still to be found out or decided. | Open, investigated, Closed with a resolution. |
| **Defect Candidate** | We suspect the behavior is a defect (source "suspicious behavior"). Only that source creates a Defect Candidate. | Closed as "intended behavior" (it stays a closed Defect Candidate), or the BusinessOwner approves it and it becomes a Legacy Defect. |
| **Legacy Defect** | The client's BusinessOwner confirmed that the behavior is a defect and asked to **reproduce it as it is**. Approver name and date are recorded in the resolution. | Created from a Defect Candidate by approval. Always Closed. Blocker is always No. |

**Approval changes certainty, not what we build.** Every Known Issue of every type is reproduced exactly as the source behaves and carried into the test basis. Before approval we write "we suspect a defect"; after approval we write "the client confirms it, reproduce it". An unapproved suspect is never quietly fixed.

A Defect Candidate that becomes a Legacy Defect keeps its code; only `type` and `resolution` change. A reconciliation (a failed test scenario that exposes original behavior) creates a Defect Candidate, found in testing.

## 3. Status

| Status | Meaning |
|---|---|
| Open | Raised, nobody is working on it. |
| Investigation with System | Being clarified from the source application itself (open it in the Designer, run it, request read access). Reading to be confirmed (open question 12 in the plan). |
| Investigation with SME | Waiting for or working with an expert or the owner. |
| Closed | Nothing left to find out or decide. |

While investigating, `resolution` is a dated log (who, what was done, what was found); when it closes, the last entry states the outcome. An Open Question or Defect Candidate may move between the two investigation statuses more than once. A Legacy Defect is always Closed ("closed" means nothing is left to clarify, not that it disappears).

## 4. Blocker and effective blocker

`blocker: Yes` means the stories that cite the issue stay in **draft** until it is Closed. It is set per record from the source default (section 5), then adjusted. It is always No for a Defect Candidate by default and always No for a Legacy Defect.

**Effective blocker is derived, never stored.** While issue A is not Closed and A blocks issue B (a `GR-BLK` group, section 8), the stories that cite B stay in draft, whatever B's own flag says; the same follows along a chain of blocks. A story that cites a group is held if any member that touches the story's objects is held. Scripts and verifiers compute this; no agent writes it into a record.

## 5. Sources, default owner, blocker and type

| Family | Source | Meaning | Type | Default owner | Blocker | Closed by |
|---|---|---|---|---|---|---|
| Missing information | **Access denied** | The read interface refused (HTTP 403); we have no name, no properties. | Open Question | Security, AppianSME | Yes | Access granted, or an export supplied. |
| | **Missing property** | The object is readable but a property (timeout, error handling, request body) is absent. | Open Question | AppianSME | Yes for integrations, otherwise No | Export, or the SME reads the Designer. |
| | **Unclear source** | The representation is contradictory or ambiguous (a condition shown as a constant `true`; two objects with one name). | Open Question | AppianSME | No | The SME checks in the Designer. |
| | **Source conflict** | Export and live interface disagree. Live wins for behavior; both values are kept. | Open Question | AppianSME | No | SME confirms. |
| | **Input not provided** | An expected file or script was not delivered. | Open Question | BA | Yes if others depend on it | BA requests it from the client. |
| | **External counterpart unknown** | The application calls an external system whose contract, owner or availability is not documented. | Open Question | Architect | Yes | The owner supplies the contract; another application's inventory may hold it. |
| Decision needed | **Intent unknown** | The code does something and we do not know why (hard-coded value, flag always off). | Open Question | BusinessOwner | No | The owner answers. |
| | **Scope undecided** | An object exists and nobody knows whether it is in use. | Open Question | BusinessOwner, Architect | No | Backlog grooming. |
| Looks wrong | **Suspicious behavior** | Looks like a defect, found in analysis or in testing. | **Defect Candidate** | BusinessOwner | No | Closed as intended, or the client approves and it becomes a Legacy Defect. |

Only "suspicious behavior" creates a Defect Candidate. Every other source creates an Open Question.

**UI visual detail is not a Known Issue.** Missing screenshots are a systematic limitation of every run: record it once ("UI baseline not captured") in the run's limitations. In a story's UI fidelity write `NOT IN SOURCE: needs screenshot` for the specific detail, without a code.

## 6. Fields of a Known Issue

| Field | Content |
|---|---|
| `code` | `KI-001`. Allocated once by the registry import (section 9), never reused, never changed. Exists only in the registry. |
| `type` | Open Question, Defect Candidate or Legacy Defect |
| `status` | Open, Investigation with System, Investigation with SME, Closed |
| `blocker` | Yes or No (the effective blocker is derived, section 4) |
| `source` | One of the nine sources (section 5) |
| `owner` | Who answers or approves. For a Legacy Defect, the approving BusinessOwner. |
| `description` | What we know, what is missing, what would close it. For a defect, what the system does today. |
| `evidence` | Object, location, short quote. For a gap, where we looked. |
| `components` | Every affected object as `{application, objectId, specifics}`, with per-component specifics where they differ. |
| `resolution` | Dated log while investigating; the final outcome when Closed. For a Legacy Defect: "reproduce as-is", approver, date. |
| `category` | Defect Candidate and Legacy Defect only: one of null-handling, error-handling, dead-end, bypass, race-condition, inconsistency, validation-gap, security, data-integrity, other (fixed list, basis interpreted, a filter column in the registry workbook). Never on an Open Question. |

Bookkeeping fields (not part of the eleven): `approval` (`{approver, date}`, set when a Defect Candidate becomes a Legacy Defect), `origin` (`{application, localId}`: the temporary id in the application's inventory, kept as provenance; it is not an alias, nothing is merged), `basis`, `createdAt`, `updatedAt` and `ownedFields` (the fields the registry owns, which the import never overwrites).

Stories find their Known Issues through `components` and through groups; there is no separate story field to keep in sync. `groups`, `effective blocker` and `applications` are **derived** (written into views and workbooks, not stored on the record).

## 7. Treatment rules

1. **Behavior is preserved as it is.** Every question about why the code does something is answered "the code does X; the reason is UNKNOWN (KI-xxx)".
2. **Blockers hold stories in draft.** A story that cites an effective blocker is marked draft; before implementation a person closes it.
3. **Non-blockers travel with the story** in its "Open questions" section, with type, status and owner.
4. **Create a Known Issue only for a real gap.** The answer is not derivable from the input (state where you looked); it asks for one precise fact a named owner can answer; it matters for scope or a test; it blocks only if scope or a test basis cannot be fixed without it.
5. **One record per instance. Never merge.** Thirteen integrations without a timeout are thirteen records. Records that belong together are **linked in a group** (section 8). A subagent never tries to avoid duplicates by guessing what other batches found.
6. **Cross-application questions belong to the Verification Coordinator.** If two applications share an external system and one inventory knows what the other lacks, the verifier raises a finding; it does not edit either inventory or the registry. The BA (or the registry step on the BA's instruction) records the group.
7. **Story writers do not create inventory records or Known Issues.** A gap found while writing a story is sent as a finding to the Inventory Agent; the story carries the code once it exists (after the import, through `issue-map.json`). Until then it carries an inline `NOT IN SOURCE` / `UNKNOWN` remark and the finding id.
8. **The BA owns the registry.** QA, SMEs and the Verification Coordinator send input (answers, findings) to the BA. Only the BA, or an agent acting on a BA finding, changes `type`, `status`, `blocker`, `resolution` or a group.

## 8. Groups (linking, never merging)

A **group** links Known Issues that belong together. Every member keeps its own code, evidence, status and resolution.

| Type | Code | Meaning | Shape |
|---|---|---|---|
| similar to | `GR-SIM-001` | The issues are alike (candidate filter: 80% similarity or more on the statement). | set, no roles |
| blocks / blocked by | `GR-BLK-001` | Some members cannot be resolved until others are closed. | directed: each member has role `blocker` or `blocked` |
| causes / caused by | `GR-CAU-001` | One issue explains others. | directed: each member has role `cause` or `effect` |
| linked to | `GR-LNK-001` | Related in some other way; the reasoning says how. | set, no roles |

The counter runs per type. Codes are never reused.

**Fields:** `code`, `type`, `reasoning` (short, mandatory, never empty), `members` (list of `{issue, role}`; no role for SIM and LNK), `confirmedBy`, `date`, `state` (`active` or `closed`), and for SIM `lowestSimilarity` (the lowest pairwise similarity among members).

**Rules**
1. An issue may belong to any number of groups. Groups may span applications.
2. **SIM:** a script proposes candidate sets at 0.80 similarity or above over statement text. Similarity is not transitive (A close to B and B close to C do not make A close to C), so the **coordinator confirms every group** and records the decision in `state.json` `decisions` with the reason. An issue is in at most one SIM group; if it would be in two, merge the **groups**.
3. **Type is fixed at creation.** To change the type, create a new group, close the old one (`state: closed`, reason in `reasoning`) and never reuse the old code.
4. **No automatic status propagation.** When a cause closes, the BA decides what happens to its effects. When a blocker closes, the blocked issue is not closed; only its effective hold ends.
5. **Stories may cite a group once** instead of every member: `KI-007 to KI-019, group GR-SIM-003 (13 integrations without timeout)`. Every member whose components touch the story's objects is then considered cited.
6. Effective blocker: section 4.
7. The analyzer still reports **one issue per instance**; grouping happens after all batches finish, in the registry step (section 9).

**Mechanical checks** (run by the inventory self-check at grouping time, repeated by the Inventory Verifier as IV9):
- at least 2 members;
- every member code exists;
- no cycle in the `GR-BLK` graph or the `GR-CAU` graph;
- `reasoning` present and non-empty;
- a role on every member of a directed group, and at least one member of each role;
- no issue in more than one active SIM group;
- no Closed issue that is blocked by an open issue (a blocked issue cannot be closed before its blocker).

Scripts: `tools/ki_similarity.py` proposes SIM candidate sets (it confirms nothing), `tools/ki_groups.py` adds and closes groups and runs the checks above (`check`, `add`, `close`, `effective-blockers`). If a script is missing or fails, list issues of the same source by object type, compare their statements by hand and log "grouped by hand".

## 9. One registry for the whole project, and code allocation

The Registry of Known Issues is **one document for the project**, not one per application: `registry/known-issues.json` and `registry/known-issues.xlsx`, owned by the BA. It holds the issues of every application (`components` carry the application and the object id) and every group, including groups across applications.

**Registry import** (a project-level step; first project-level phase of the Inventory Coordinator after the application inventories finish; also run again after any inventory change): `python -I tools/ki_import.py --project <PROJECT> [--apps A,B] [--dry-run] [--run-id RUN-...] [--force-gate] [--force-close]`.
0. **Guards, before anything is written.** Every application needs `work/quality-gate.json` with `passed: true` (`--force-gate` overrides, recorded in the log and the registry decisions); `project.json`, when present, must list unique valid appCodes and every imported application; two application folders must not share an appCode; an import that would close more than 30% of an application's open issues is refused (`--force-close` after the BA has looked at the inventory: an empty or truncated inventory looks exactly like this). A refusal writes nothing.
1. Take the project lock (`registry/run.lock`, same rules as `agents/shared/run-state-and-logging.md`). One writer at a time. Inside a run that already holds the lock (`ba_state.py init` printed its `runId`) pass the same id (`--run-id`, or the environment variable `BA_RUN_ID`): the import re-enters that lock and leaves it held; a lock held by another run is refused.
2. For every application, read `candidateIssues` and `candidateRisks`. For each record whose `{application, localId}` is not in the registry `mapping`, allocate the next `KI-xxx` (or `RK-xxx`) code (a plain counter, never reused) and create the record with type and source as in sections 2 and 5 (the type follows the temporary id prefix and the source).
3. A record already imported keeps its code. The import **updates only the fields the inventory owns** (`description`, `evidence`, `components`, `source`, `category`, `basis`) and **never overwrites fields the registry owns** (`ownedFields`: `type`, `status`, `blocker`, `owner`, `resolution`, `approval`, groups). The first import takes `owner` from the inventory; from then on the BA's value stays, even if the inventory says something else.
4. A record that an inventory no longer contains is not deleted: it is set to Closed with the resolution "no longer raised by the inventory (finding id)" and the status it had is remembered. If a later inventory raises it again it reopens with that earlier status (an issue that was under investigation does not fall back to Open). Codes are never reused.
5. Write `registry/import-report.json` (per application: allocated, updated, unchanged, closed, reopened, `inventoryHash` = sha256 of `inventory.json` at import, and `changedCodes` `{added, updated, closed, reopened, groupsChanged}` with KI and GR codes), the registry `mapping` and `importLog` (which keeps `inventoryHash` and `changedCodes` per run), and per application `apps/<APP>/inventory/issue-map.json` (`{application, importRun, inventoryHash, changedCodes, issues: {localId: KI}, risks: {localId: RK}}`), atomically. `ba_project.py fresh` compares the recorded `inventoryHash` with the inventory now; the Story Writer uses `changedCodes` to find the stories to redo. The import never changes an inventory file.
6. Propose grouping candidates (section 8, `tools/ki_similarity.py`); the coordinator confirms them.
7. Regenerate the workbook (section 11).

**Order of work:** inventory (per application) then registry import then stories. **Stories cite only imported codes.** Issues found later (change mode, verification findings, test results) go through the same import. The import is idempotent: a second run allocates nothing for records already imported.

By-hand fallback when `ki_import.py` is missing: walk the registers, allocate codes in order, keep the mapping table in the registry file, write `issue-map.json`, and state "imported by hand" in the report.

## 10. The Portfolio Index (project-level, derived)

*Name proposed 2026-12-10; confirm.* Files: `registry/portfolio-index.json` and `portfolio-index.xlsx`. It holds three sections:

| Section | Content |
|---|---|
| External-systems register | One row per external system (`ES-001`): the applications and integrations that use it; for each of authentication, base URL, contract, owner: known (which application and source knows it) or UNKNOWN |
| Shared-assets index | Tables, groups, constants, folders and documents, queues, connected systems, integrations and plugins, by normalized key (`SA-001`), with the applications that use each |
| Application-to-application edges | Resolved `unresolvedReferences`: which application calls a process model, reads a record type, uses a rule, shares a group or a constant of another |

**It is derived and regenerated; nobody edits it by hand.** The **Inventory Coordinator** builds it as the last project-level step, after the registry import, with `python -I tools/portfolio_build.py --project <PROJECT> --out registry/` (then `python -E tools/portfolio_to_xlsx.py registry/portfolio-index.json registry/portfolio-index.xlsx`): global UUID index across all inventories and their `sourceManifest.json`, normalized keys, resolution of `unresolvedReferences`, and a `matchConfidence` (`exact`, `normalized-name`, `name-and-type`) for assets known by name only. A UUID match is exact; a name-only match is a candidate (`confirmed: false`) until the coordinator or the BA confirms it in `registry/portfolio-confirmations.json`, which the builder reads on the next run so confirmations survive a rebuild. Ids (`ES-`, `SA-`, `AE-`) stay stable across rebuilds through `registry/portfolio-ids.json`. The builder never edits an inventory or the registry. By-hand fallback: build the UUID index by reading each application's `parsed.json`, join on UUID, mark every match "by reading" with its method.

**The Verification Coordinator does not build it.** The cross-application verifier reads the index and verifies it against the inventories (checks 5.7 to 5.10). A writer does not grade its own work, and a verifier never copies values from one inventory to another.

**Links to the registry:** the index points to the Known Issues of each entry (derived from the registry `components`, written to `registry/portfolio-links.json` as `{"KI-001": ["ES-001", "SA-004"]}` and shown in the registry workbook as `Portfolio links`). The same issue in two applications becomes a `GR-SIM` group in the registry.

Both project documents share one project-level lock and each has its own state and log (`agents/shared/run-state-and-logging.md`).

## 11. The registry workbook

Generated from `registry/known-issues.json` by `python -E tools/ki_to_xlsx.py registry/known-issues.json registry/known-issues.xlsx --portfolio-links registry/portfolio-links.json` (needs `XlsxWriter` for the dynamic-array formulas, hence `python -E`; falls back to `openpyxl` with helper-row formulas); never typed by hand. It is a **read-only view**: changes go through findings (`agents/shared/change-mode.md`, section 5). If the generator is missing or fails, deliver `known-issues.json` alone and say so in the run limitations; never type workbook content by hand. Sheets:

| Sheet | Content |
|---|---|
| Issues | One row per issue: code, type, status, blocker, **effective blocker** (derived), source, owner, description, evidence, components (`application:object`), resolution, category, origin, and the derived columns **Groups** (the group codes that contain the issue, for example `GR-SIM-003; GR-BLK-001`), **Applications** and **Portfolio links** (`ES-`, `SA-` ids). A basis band sits over the columns that have a basis |
| Groups | One row per group: code, type, reasoning, **Members** (codes, with the role in brackets for directed groups), member count, confirmedBy, date, lowest similarity (SIM), state |
| Membership | Flat: group, issue, role. One row per membership. |
| Issue View | An input cell for a `KI-` code (a drop-down over the Issues codes). Below it: (1) the issue row; (2) every group that contains it, with type, reasoning, state and members; (3) the co-members of those groups: issue, status, type, group, role |
| Risk Register | `riskRegister` records (section 13): code, description, evidence, components, related issues, source, basis, state. No rating column |
| README | Legend, basis colours, generation time, the Excel version note |

**Issue View formulas.** Excel 365 or 2021: `FILTER` (spilled ranges), for example groups of the issue `=FILTER(Membership!A2:C2000, Membership!B2:B2000=$B$1)` and co-members `=FILTER(Membership!A2:C2000, ISNUMBER(MATCH(Membership!A2:A2000, <groups spill>, 0)) * (Membership!B2:B2000<>$B$1))`. **Fallback for older Excel** (no dynamic arrays), generated into a second block on the same sheet: helper rows filled down to a fixed length with `IFERROR(INDEX(Membership!A:A, AGGREGATE(15, 6, ROW(Membership!$B$2:$B$2000)/(Membership!$B$2:$B$2000=$B$1), ROWS($A$5:A5))), "")`, and `TEXTJOIN` where available. Both blocks are generated because the Excel version in use is not known (`project.json` `excel.dynamicArrays`, open point). The simple filter also works everywhere: an autofilter "contains `KI-001`" on the **Groups** column of Issues and on the **Members** column of Groups.

## 12. Stories

Stories keep **two sections**:

| Section | Contains |
|---|---|
| **Legacy defects** | Legacy Defects only (confirmed, Closed). Each is cited by its KI code, with what the system does today; the conditions of satisfaction reproduce the behavior. |
| **Open questions** | Every Open Question and every Defect Candidate that is not closed, labelled by type, with status, owner and the blocker flag. |

A closed Open Question or closed Defect Candidate is not listed; its answer is applied to the conditions that cite its KI code. A story may cite a group once (section 8, rule 5). "None" in "Legacy defects" means no confirmed defect touches the story's objects.

## 13. The Risk Register (project-level, in the registry)

`riskRegister` in `registry/known-issues.json` and the sheet **Risk Register** of the registry workbook (decision D34). It holds factual statements of what could go wrong and why, **with no rating**: no severity, likelihood, priority or mitigation (assessment is on hold, `docs/assessment-methodology-for-review.md`). Rating columns may be added after the methodology review.

| Field | Content |
|---|---|
| `code` | `RK-001`. Allocated by the registry import from one counter, never reused |
| `description` | What could go wrong and why, factual |
| `evidence` | Object, location, short quote |
| `components` | `{application, objectId}` list |
| `relatedIssues` | `KI-` codes, when the risk comes from an unknown or a suspected defect (translated from the inventory's temporary ids) |
| `source` | The analysis step or pattern that raised it |
| `basis` | observed, derived or interpreted |
| `state` | `active` or `closed` (an inventory that no longer raises it closes it; never deleted) |
| `origin` | `{application, localId}` (the temporary `R-` id) |

A risk is not a Known Issue: a Known Issue is something unknown or suspected wrong. Risks have no types, statuses or groups. The BA owns the register; QA, SMEs and verifiers send input to the BA like for Known Issues.
