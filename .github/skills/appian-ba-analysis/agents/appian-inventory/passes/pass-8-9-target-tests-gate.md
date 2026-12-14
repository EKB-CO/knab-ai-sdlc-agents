# Passes 8, 8b, 9: risk observations, test inputs, quality gate

Read this file before Pass 8. (The file name keeps the old word "target" only because `tools/inv_validate.py` looks for it by name; the content is technology-neutral.)

## No assessment (decision D29)

Disposition, complexity, drivers, size metrics for effort, impact, priority and every risk rating are **removed from the agents' logic**. The inventory documents the application as it is; it does not decide what to migrate or how. The previous method (rubrics, thresholds, weaknesses) and suggestions for a better one are in `docs/assessment-methodology-for-review.md`, marked **on hold**.

**Memo for every agent that reaches this pass:** assessment logic will be added after human review; inform the user when you are running without this logic. Put that sentence in `pass8.json` as `_note`, in `sourceRun.limitations`, and in the final report. Never fill the gap with your own scores.

## Pass 8: risk observations (candidate risks, no rating)

Write `candidateRisks` in `work/pass8.json`. A candidate risk is a **factual** statement of what could go wrong and why, for example "the outbound call has no error branch, so a failed call leaves the case in status X" (with the evidence quote). Rules:

- `id` `R-A01` (temporary local id; the registry import allocates `RK-xxx`), `description`, `evidence` (verbatim, at most 200 characters), `components` (`{objectId}`), `relatedIssues` (temporary candidate-issue ids, when the risk hides an unknown or a suspected defect: raise the candidate issue as well), `source` (the pattern or analysis step that raised it), `basis`.
- **No severity, likelihood, impact, priority or mitigation.** No recommendation. Rating columns may be added after the methodology review.
- Raise a risk only from observed structure (an execution pattern, a coupling, an unresolved reference, a state-model problem, a missing error path). One record per instance; nothing is merged.
- A risk is not a Known Issue: a Known Issue is something unknown or suspected wrong. Both may exist for the same object; link them through `relatedIssues`.

## Pass 8b: test inputs (traceability, not tests)

The test basis tells a later test agent **what must be verified for functional equivalence** and how to observe it. **Do not write test scripts, UAT scenarios, test cases or acceptance criteria.** The stored register `testBasis` is **built by `tools/inv_derive.py`** (one place for tests, decision D32). You supply the part only a model can write: `work/pass8b.json` (and the `testInputs` already written in Pass 3 to 3d) holds entries

`{"covers": "BR-001", "precondition": "<observed condition>", "input": "<what is done or supplied, literal values>"}`

for every business rule, execution pattern and candidate issue that has none yet. The script then builds each stored entry:

| Field | Content | Written by |
|---|---|---|
| `id` | `TB-001` | script |
| `covers` | the ids it traces to: business rule, transition, execution pattern, external interface, role x action row, candidate issue, equivalence trap, or an object id (what were `observables`: DB writes, e-mails, documents, integration calls, tasks, audit entries) | script from your `covers` |
| `precondition` | the observed data or state needed, plain words | you (`testInputs`) |
| `input` | what is done or supplied, with literal values from the logic | you (`testInputs`) |
| `expectedLegacy` | what the **old system does**, exactly (for a defect: the defective behavior); **copied** from the rule statement or issue description | script |
| `observe` | how to see it in the old system (UI text, DB value, document, e-mail, task, integration payload, audit entry) | script from a fixed phrase table |
| `basis` | `interpreted` for your inputs, `derived` for script-built entries | script |

There is **no priority** and no `derivedFrom`. Transitions, external interfaces, role x action rows, equivalence traps and objects are covered by script-built entries. A covered record with no `testInputs` entry gets a templated `input` (`basis: derived`) and a line in `work/derive-report.json`; read that report and fill the gaps that matter. Edge, negative and boundary conditions come from the logic (null input, limits from the traps catalog, empty or maximum lists, other time zones, each role).

Coverage required (the validator checks it): every business rule, state transition, execution pattern, external interface, candidate issue (Defect Candidates especially), role x action row and every `H` equivalence trap that applies has at least one entry; `expectedLegacy` equals the text it covers.

## Pass 9: completeness check (quality gate)

`tools/inv_validate.py --write-gate` runs the gate and writes `work/quality-gate.json` with real evidence (it is no longer part of the inventory). **Run it; do not grade yourself.** The agent may add a check, never remove one. Checks:

- [ ] schema version 3.0; no field removed in 3.0 is present; every field path is known to `schema/field-basis.json`; every record of a register that needs a record-level `basis` carries one; every interpreted record has evidence
- [ ] inventory count per type = baseline (Pass 0), or every difference is explained; zero counts present for every catalog type (including `user` and `testCase`)
- [ ] every object has purpose, capability, `status`, `source` with `origin`, `appianVersion`, `versionId`, and a non-empty `subtype`
- [ ] every UUID reference is resolved or in `unresolvedReferences` with a `reason`
- [ ] every entry point appears in at least one journey; every user task appears in a journey
- [ ] every process-model node with logic (gateway condition, script output, assignment, smart service write) appears in the rules register, a candidate issue or a pattern entry
- [ ] every group is used somewhere, or flagged; every DB table maps to a CDT/entity, or is flagged; every environment-specific constant is in the configuration register
- [ ] every plugin, external endpoint and secret location is listed, and no secret appears in any output
- [ ] every status-like field, status constant group, flag group and process model belongs to a state machine, or is marked "not stateful" with a reason; every write to a state field is a transition
- [ ] every state-machine problem has a candidate issue (`issueId`); every Defect Candidate has a `category`; every candidate issue has a component and `evidence`; no fix is proposed anywhere
- [ ] every script-found pattern candidate is confirmed, merged into one entry or dismissed with a reason (3d, 3e)
- [ ] every interface has at least one upstream or is flagged; every coupling has a writer and a reader or is flagged
- [ ] test basis coverage as listed above
- [ ] every `UNKNOWN` remark names a candidate issue with a suggested owner
- [ ] no `KI-`, `GR-` or `RK-` code appears anywhere in the inventory
- [ ] guides read are logged in `work/run.json`
- [ ] every fact found only in an export of an older application is labelled legacy (`sourceRun.legacyNotes`)

If a check fails and cannot be fixed, leave it failed and explain why. **Never report a gate as passed when it is not.** On an upgraded file (`sourceRun.upgradedFrom`) missing evidence and `basis` are warnings, not errors; report them as such. Self-check item 4 (forbidden terms in business fields) is computed by `inv_validate.py`; item 7 (group quality) is written as `passed: null`, "not applicable at inventory level (Phase G3)" and is checked in Phase G3 on the registry. Files upgraded with `upgrade_inventory_v3_0.py` should have been given `--source-root` / `--mcp-root`; if not, the manifest roots are unknown and the evidence check cannot resolve them.
