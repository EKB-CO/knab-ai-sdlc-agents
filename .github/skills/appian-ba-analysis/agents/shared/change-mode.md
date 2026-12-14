# Change mode: re-run on feedback (contract for all BA agents)

Applies when an agent is started again because a verifier or a person found something to change. Goal: understand exactly what must change, apply it consistently to every impacted record, and **touch nothing else**.

Feedback comes from two places: the Verification Coordinator (findings after a failed gate) and the BA (an answer from a subject-matter expert or the client, or the result of a failed test scenario). Both are written as findings.

## 1. Findings

A finding is one record in `findings.json` (written by the verifier, or by the BA for a human answer):

```json
{ "id": "FND-0001", "check": "<check id or null>",
  "targets": ["OBJ-0001", "BR-004", "<APP>-US-B-02.01"],
  "severity": "High|Medium|Low",
  "routeTo": "inventory|story-writer|both|ba",
  "action": "what must change, in one sentence",
  "evidence": "", "raisedBy": "verifier name, sme, client or test",
  "status": "open|applied|rejected", "response": "",
  "answer": "for a human answer: the answer text, otherwise empty" }
```

- A finding names **targets by id** (objects, register entries, stories). A finding with no target is returned to its author.
- `routeTo` follows the owner of the fact (`ba` for a person's decision, such as a Known Issue answer or an approval): a missing or wrong fact in the source description goes to the inventory; a story wording, section or coverage problem goes to the story writer; a fact that is wrong in both goes to both, inventory first.
- A human answer to a Known Issue is a finding with `answer` filled; its effect is the change plan below.

## 2. Inventory Agent in change mode

1. Read `findings.json`. Keep only findings routed to `inventory` or `both`.
Steps 2, 3, 5 and 6 are done by `tools/inv_change.py` (stdlib, never modifies the inventory). Do not compute hashes or write the changeset by hand.

2. **Write `changePlan.json` first**, before changing anything: `python -I tools/inv_change.py plan --findings <findings.json> --inventory <inv>/inventory.json --out <PROJECT>/apps/<APP>/changePlan.json` writes the skeleton (one entry per target id; findings with no target id are listed under `rejected` and go back to their author). You then fill `field`, `old`, `new` and `action` (`modify`, `add`, `remove`) for every entry. One entry per change: register, record id, field, old value, new value, reason, finding id. Entries that touch the same fact (for example a candidate issue, the rules that cite it and its test basis entry) are listed together, so the change is applied consistently.
3. **Baseline hashes.** Before applying: `python -I tools/inv_change.py baseline --inventory <inv>/inventory.json --out <work>/change/baseline-hashes.json`. It hashes every record of every register (canonical JSON, sorted keys), leaving out derived fields so a re-derivation of an untouched record is not a change. These hashes live outside the inventory file.
4. **Apply by patch-merge**, not regeneration: change only the fields in the plan. A pass is re-run only for the objects named in the plan, with the plan as extra input.
5. **Check.** After the patch and after `inv_merge.py`, `inv_subtypes.py` and `inv_derive.py`: `python -I tools/inv_change.py apply-check --baseline <work>/change/baseline-hashes.json --inventory <inv>/inventory.json --plan <PROJECT>/apps/<APP>/changePlan.json --out <PROJECT>/apps/<APP>/changeset.json --application <APP> --from-run <previous runId> --to-run <runId>`. Every record not named in the plan must be identical to the baseline. Exit code 1 means a violation (a record changed, removed or added without a plan entry): it is a defect; revert it, log it and run the check again. A planned record that did not change is a warning; read `change-check-report.json` (written next to `changeset.json`).
6. **`changeset.json`** is written by the check of step 5: `{ "added": [], "modified": [], "removed": [], "groupsChanged": [] }` with record ids of any inventory register (objects, rules, patterns, test basis entries, candidate issues by temporary id, and so on). Known Issues are never merged or superseded; one that is no longer needed is Closed in the registry, not removed. `groupsChanged` lists group codes created, closed or whose members changed (filled by the registry step, see step 8). This is the only input the story writer needs from the inventory side.
7. **Review the change.** A fresh Inventory Reviewer (`agents/appian-inventory/appian-inventory-reviewer.agent.md`) checks every added or modified record of `changeset.json` against the raw source, from all five perspectives, and the fix round follows as in a full run. Then run the validator, the evidence check and the application review on the changed inventory.
8. **Project-level follow-up.** Any added or modified candidate issue or candidate risk must go through the registry import (`tools/ki_import.py`, `agents/shared/known-issue-handling.md`, section 9) before a story cites it; the import allocates its `KI-xxx` or `RK-xxx` code and rewrites `issue-map.json`. A person's answer to a Known Issue is recorded in the registry by the BA's finding (section 5), not by editing the inventory. After the import mark the Portfolio Index **stale** and rebuild it (section 10 of that file) when a changed record touches an external system, a shared asset or an unresolved reference.

## 3. Story Writer in change mode

1. Read `changeset.json` and the findings routed to `story-writer` or `both`.
2. **Trace index.** Build (or load) `stories/trace-index.json`: for every inventory id (object, rule, state, pattern, coupling, test basis, known issue) the stories that cite it. The index is rebuilt from the closing brackets of steps and conditions, so it never drifts.
3. **Dirty set.** A story is dirty if (a) a finding targets it, or (b) it cites an id in the changeset, or (c) it depends on a dirty story and the change alters what that story provides, or (d) it cites a Known Issue code or a group in the `changedCodes` of the registry import (`updated`, `closed`, `reopened`, `groupsChanged`, read from `inventory/issue-map.json`; the changeset names candidate issues by temporary id, so translate them through `issue-map.json`; after several imports take the union of the registry `importLog` entries since your last `importRun`). Write the dirty set and the reason for each story into `stories/change-plan.json` before editing.
4. **Per dirty story choose:** patch (change named steps and conditions), regenerate (the story's inputs changed too much), split or merge (size or coverage changed). Prefer patch. Keep story ids stable; a split or merge records old ids as superseded.
5. **Apply consistency:** when one fact appears in several stories (a shared contract, a shared rule), change every story that states it in the same run.
6. **Check.** Every story outside the dirty set must be hash-identical to its stored hash in `stories/index.json`. Any difference is a defect.
7. Update the index, the trace index and the coverage report for the dirty set only, then run the aggregate checks (coverage, duplicates).
8. A story that cites a group is dirty when the group's membership or one member's status or type changes (`groupsChanged` in the changeset).

## 4. Verification in change mode

1. Re-verify, in full (every statement against the source, check 4.6):
   - the dirty set the story writer reports;
   - **every story that rests on something that changed**, computed by the verifier itself from the story brackets, not taken from the writer: a story citing any id in `changeset.json`, or citing an object whose source file hash in `sourceManifest.json` differs from the last verified round. A story in this set that the writer did not report is also a finding against the writer's trace index.

   Run the mechanical checks (brackets, ids resolve, forbidden terms, coverage 2.1 to 2.5) on **every** story, and the aggregate checks that can change when any story changes (duplicate conditions across stories, cross-application checks). Only stories where nothing they rest on changed get a regression sample (default: 1 in 10, at least 3, stratified by story type): they were verified in full in an earlier round, and the sample guards against an unexpected side effect.
2. Close the findings that now pass; keep the rest open and carry them to the next round.
3. After three rounds on the same finding, stop and report it to the BA as not converging.

## 5. Human answers (Known Issues)

The BA turns an answer into a finding with `answer` and the Known Issue's `KI-` code. The registry step (the Inventory Coordinator in project mode, on the BA's finding) updates the issue in the project registry (status, resolution log; type when a Defect Candidate is approved or closed as intended) and the inventory agent updates every record that depends on the answer, according to the plan in section 2. The story writer updates the conditions that cite the issue. A Known Issue that closes with "intended behavior" changes no behavior; it only records the answer and lowers the story's uncertainty. A Defect Candidate approved by the BusinessOwner becomes a Legacy Defect (approver and date in the resolution); the story moves it from "Open questions" to "Legacy defects". Closing an issue never closes the issues it is linked to; the BA decides about linked issues (`known-issue-handling.md`, section 8).

## 6. Rules common to all agents

- No regeneration of untouched records or stories, ever. A change that cannot be expressed as a patch is reported to the BA.
- Every change is traceable: finding id, plan entry, changeset entry, log event.
- The plan is written to disk before execution, so a crash resumes the plan (`agents/shared/run-state-and-logging.md`).
- Change mode never fixes source behavior. A finding that asks to "correct" legacy behavior is returned to its author.
