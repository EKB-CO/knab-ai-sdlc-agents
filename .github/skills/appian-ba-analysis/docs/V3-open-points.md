# V3 open points and assumptions (for the user to confirm later)

Written 2026-12-11 with `docs/V3-CONTRACT.md`. Workers implemented the assumptions below without asking. Each line says what was assumed, why, and what changes if you decide otherwise. Plan questions that are still open (12, 15, 16, 18 to 23) are in `docs/ba-agents-audit-and-plan.md` section 9.

## A. The 8 contradictions found when recording the decisions

| # | Contradiction | Assumption used | If you decide otherwise |
|---|---|---|---|
| 1 | Capabilities are interpreted, yet kept (D38) while the principle is "observed only" | Kept and tagged Interpreted; optional `anchors` field for a later observed replacement | Replace by entry-point areas: schema, merge, story coordinator and criteria 2.5 change |
| 2 | Without `disposition`, every object needs story coverage | Coverage rule with a "Technical and shared objects" appendix and reason codes (contract 6.4) | A different appendix policy, or a story per object |
| 3 | `testBasis.input` is written by the model only for rules, patterns and candidate issues | Transitions, external interfaces, role x action rows, traps, objects stay script-built (`basis: derived`) | The model writes every input: more tokens, more `testInputs` |
| 4 | Keeping derived data (D41) removes most of the size saving | Accepted | Move derived registers to a sidecar file (reverses D41) |
| 5 | `executionPatterns` required `risk`, `testHint`, `confidence`, all removed | Required: `id, kind, objectIds, where, driver, explanation, evidence, basis`; `bound`, `sideEffects`, `termination` optional | Stricter or looser required list |
| 6 | PII consumers (xlsx, report, data and security story writers) | Removed everywhere; no Open Question for data classification | Add a classification Known Issue per application |
| 7 | With only USER and SYSTEM personas the group-level security matrix rows disappear | One row per object-security level; remark and one candidate issue per application | Ask the client for groups before stories are written (blocker Yes) |
| 8 | Story confidence has no definition (plan question 16) | Working rule in contract 6.6, now using `basis` | Your definition replaces it in the verification coordinator |

## B. Names, ids and fields I introduced

- **`sourceRun.appCode`** (the `<APP>` of ids and file names; pattern `^[A-Z][A-Z0-9]{1,7}$`). The old free-text `prefix` stays as provenance.
- **`objects[].counts`** replaces `parts` and `metrics` (F-010, F-034); **`objects[].basis`** and **`objects[].evidence`** replace `(inferred)` and the self-graded confidence.
- **`candidateIssues`** (inventory) with temporary ids `Q-A01` / `LD-A01`; the type is implied by the prefix; **`candidateRisks`** with `R-A01`. The registry allocates `KI-` and `RK-`. **`inventory/issue-map.json`** carries the mapping for stories.
- **Risk Register** codes `RK-001`; entries come from `candidateRisks` (pass 8) and have no rating. If you prefer the BA to write them by hand only, the inventory register is dropped.
- **Registry support files:** `portfolio-links.json`, `portfolio-ids.json`, `portfolio-confirmations.json`, `group-candidates.json`, `import-report.json`.
- **Portfolio Index name** and folder `registry/` still proposed. Ids `ES-`, `SA-`, `AE-`.
- **`externalInterfaces.locality`** (`external|database|internal`) implements the "internal/external flag" of the integrations merge (F-079).
- **`unresolvedReferences.reason`** codes replace the free-text note (F-049).
- **`testInputs`** is a pass-file key (not stored in the inventory); the stored `testBasis` is generated.
- **`PER-USER`** only as the fallback; **`PER-SYSTEM`** whenever automated actors exist. Your wording was "USER and SYSTEM when no data"; confirm that SYSTEM may also appear when persona data exists.
- **Pass numbering unchanged:** `pass8.json` now holds risk observations, `pass8b.json` test inputs. Rename later if it confuses.
- **Quality gate** moves from the inventory to `work/quality-gate.json`.
- **`needsOptimisticLocking`** moves to the optional target-hints overlay (F-067).

## C. Decisions still needed from you (not blocking the build)

1. **Excel version** in use (dynamic arrays and `FILTER` need Excel 365/2021). The generator writes both `FILTER` and a fallback block until you answer.
2. **aiSkill prompt text:** the catalog says "presence and purpose only, no full text". Confirm.
3. **Document and aiSkill content:** metadata only (agreed for documents).
4. **Test fixtures:** `testing/ICP/fixtures` (2.2 pass-file builder) is not rewritten; the 3.0 inventories for tests come from the upgrade script. A 3.0-native fixture is a later job.
5. **Real run:** the first real run must confirm `sourceManifest.json` content, MCP `getObjectSecurity` yield, DB-table MCP calls, and `tempoReport` encoding (5 files could not be opened here; Windows path length).
6. **Deck, diagram and `ba-agents.src.html`** are not updated (they show the old model and 28 checks).
7. **Capabilities** (see A1) and **who writes risk observations** (B).
8. **Old verification checklists** (`real-app-verification-checklist.md` and two others) are marked superseded, not rewritten.
9. **Plan questions** 12 (meaning of "Investigation with System"), 15 (reopening a Legacy Defect), 16 (story confidence), 18 to 23 (see plan section 9).

## D. Risks I want you to know about

- `inv_merge.py`, `inv_derive.py`, `inv_validate.py` and `inventory_to_xlsx.py` are large changes in one step; the mini tests (contract section 7) are the first safety net, and the real test is yours.
- Existing 2.2 inventories are never changed. They can only be read through the upgrade script, whose output is flagged `upgradedFrom: "2.2"` and gets warnings, not errors, for missing evidence and `basis`.
- Python Excel libraries (`openpyxl`, `XlsxWriter`) live in the user site-packages on this machine; scripts that need them must be run with `python -E`, not `python -I`.
