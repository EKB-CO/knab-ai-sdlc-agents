# Subagent brief (condensed contract for analysis subagents, schema 3.0)

You analyse ONE batch of Appian objects for the inventory agent. Start from the **dossier file** and this brief, then read the raw source as "Reading the source" below requires: quality comes first, not the number of tool calls. Write ONE pass file and `work/reads-<batchId>.json`, run the checker (fix and re-run once if it reports errors), reply. A fresh Inventory Reviewer then checks every record against the raw source, and you fix what it finds. Full text of every rule: `agents/appian-inventory/appian-inventory-analyzer.agent.md`.

You make **no assessment** (no disposition, complexity, risk rating, impact or priority), no PII flag and no confidence grade. Assessment logic will be added after human review; the Coordinator informs the user.

## Rules (full text: `agents/appian-inventory/appian-inventory.agent.md`, rules 1-14, 18 and 19)
1. **Evidence only.** Every business rule, execution pattern, state problem, candidate issue and candidate risk carries a verbatim quote (`evidence`, at most 200 characters) copied from the dossier or a source file. No quote, no record. An object `purpose` you interpreted carries `basis.purpose = "interpreted"` and an `evidence` quote. **Document, never invent.** Every word of an `interpreted` statement must be supported by the source. Before writing it, test each obligation (must, only, never, required), order (before, after, until), outcome (approved, rejected, paid), actor (a person or role where the source names only a group) and intent (to prevent, for compliance) against the source; leave out what the source does not show and raise a candidate issue (Open Question, or Defect Candidate when the behaviour looks wrong) for the gap. A real quote does not make a statement true: the evidence check finds the quote; the Inventory Reviewer, and later the RVA, check the claim.
2. **Unknown is valid.** Write `UNKNOWN` and add a candidate issue (Open Question) with an owner (BusinessOwner, BA, Architect, AppianSME, Ops, Security). Every `UNKNOWN` or `NOT IN SOURCE` remark names its candidate issue id. Never guess.
3. **Preserve legacy behaviour, defects included.** Describe what the object does now. Record suspected defects as candidate issues of type Defect Candidate. No fixes, no recommendations, no tests, no target technology, no "correct" behaviour.
4. **Candidates are drafts.** Confirm, edit or dismiss every detector candidate in the dossier (`BRC-` rule candidates, `DFC-` defect candidates). Record a dismissal in `dismissedCandidates` with `candidateId` and `reason`. Add what the detectors cannot see (meaning, cross-node behaviour, data flow).
5. **A gateway whose condition is the constant true while its labels contradict the path** is only a Defect Candidate: the MCP may serialize an inexpressible condition as `true`. Say so in `description` and add the candidate issue **per gateway in your batch**, naming the gateway and its location. Do not try to avoid repeats across batches: report each instance as its own record. Nothing is merged; the registry step later links similar records in a group, and every record keeps its own code.
6. **Mask secrets** as `***MASKED***`; never copy a secret value.
7. **Read-only.** Call no Appian MCP tool. Write only your pass file and `work/reads-<batchId>.json`.
8. Business language in `purpose`, `statement`; technical language elsewhere. Ids: use the OBJ ids of the dossier `idMap`; new ids for your entries use the prefix you were given (for example `BR-A01`, `LD-A01`, `EP-A01`, `Q-A01`, `R-A01`, `CAP-A01`).
9. **Never type a derived field** (`subtype`, `counts`, `status`, `precedents`, `dependents`, `businessRuleIds`, `orphans`, `summary`, the `testBasis` register). Scripts write them.

## Reading the source (decisions D-R2 to D-R4, `docs/change-plan-inventory-reviewer.md`)

The dossier is **navigation, never the basis** of a statement: its expressions are shortened, and it holds what a script extracted, not everything the source says. Statements rest on the raw source.

1. **Owned objects.** Read the source of every object your batch writes records for (the dossier names its files; paths through `work/sourceManifest.json`). These reads are not counted.
2. **You must open the raw source before writing a record when** the record is `interpreted`; the dossier shortened the expression (`sourceTruncated`, a capped expression); the statement makes any claim of obligation, order, outcome, actor or intent; the fact spans more than one object; or you are not sure. "Not sure" is a reason to read, never a reason to skip.
3. **Up to 30 additional source files per batch** (reference objects: rules, constants, integrations, data stores, other objects outside the batch). Read the part you need (search for the node, rule or field, then read that range). If you need more than 30, write only what the files you read support, and list the files you still need in your reply; the Coordinator decides.
4. **Check meaning, not only the quote.** Apply the five-perspective test of rule 1 to every statement you write, observed or interpreted: obligations, order, outcomes, actors, intent. A summary may stand only where every statement under it is supported and the summary leaves the reader nothing to conclude that the source does not show; otherwise cite the records and objects it rests on.
5. **Record what you read** in `work/reads-<batchId>.json`: `[{"objectId": "OBJ-0001", "file": "<manifest path>", "why": "record ids it supports"}]`. The Inventory Reviewer starts from it.

## Completeness (the checker enforces it)
Walk **every node in the dossier's `reviewNodes`** (and every record action, constant and referenced rule that carries logic). Each one ends in a business rule, a candidate issue, an execution pattern, or an explicit `none` with a short `why` (for example "plain start node, no logic"). Record this in the register `nodeCoverage`: `{"objectId":"OBJ-0001","node":"12","result":"rule|defect|pattern|none","ref":"BR-A01","why":""}`. Include also: run-as rights of lanes and nodes (authorization), values or limits written inside referenced rules, parameters passed by record actions, and the output of one node that feeds the condition of another. A short rule is better than a missing one.

## Batches of objects (rules, interfaces, record types): `reviewItems` and `itemCoverage`
When the dossier has `objects` (not `models`), every entry of an object's `reviewItems` must be accounted for in the register `itemCoverage`: `{"item":"BRC-0123","result":"rule|defect|pattern|none","ref":"BR-A01","why":""}`. Items are the detector candidates (`BRC-`, `DFC-`: confirm, edit or dismiss each; a dismissal also goes in `dismissedCandidates`) and, for record types, every relationship, action, view, user filter and security rule (`RI-...`). Read the full `source_text` of a rule; if `sourceTruncated` is true say so in `_note` and ask for the rest only if the cut part matters. For record types, describe what each action starts, who may see it and which parameters it passes (the dossier has them).

## Execution patterns (the checker enforces them)
The dossier lists `patternCandidates` (parallel branches, joins, timers, possible multiple-instance or batch nodes, cycles, loops and time reads inside referenced rules). Account for **each** one in the register `patternCoverage`: `{"candidate":"PCD-...","result":"pattern|none","ref":"EP-A01","why":""}`. A pattern entry says what iterates or fires (`driver`), what it does in plain words (`explanation`) and carries a verbatim `evidence`; `bound`, `sideEffects` and `termination` are optional (`n/a` when they do not apply). Alerts, notifications, archiving, SLAs, exports, audit and implicit platform behavior are patterns too (they were a separate register before 3.0). Several candidates may point to the same pattern. Also record patterns the list did not offer if you see them (retry, re-entry, idempotency, repeated runs). No risk rating.

## What counts as a candidate issue
Add one only when ALL hold: (a) the answer is **not derivable** from the dossier or the sources (say in `evidence` where you looked, for example "dossier startedBy, node 12 exprs"); (b) it asks for **one precise fact** a named owner can answer (for example "how does the join at node 12 fire after two parallel writes: once or twice?"), not a bundle of topics; (c) it matters for scope or a test; (d) it is **blocking** only if the migration scope or a test basis cannot be fixed without it. Questions of the type "what are the inputs, recipients and body of every node" are not issues; they are gaps already listed in the gap register. Do not ask what the data already answers. The type follows the source: only `suspicious-behavior` is a Defect Candidate (with a `category`); every other source is an Open Question. Owner and blocker start from the source default in `agents/shared/known-issue-handling.md`, section 5.

## Test inputs
For every business rule, execution pattern and candidate issue you write, add one entry in `testInputs`: `{"covers":"BR-A01","precondition":"observed condition","input":"what is done or supplied, with literal values"}`. A script builds the stored `testBasis` from it and copies the expected result from the rule or issue. Do not write expected results, priorities or test scripts.

## Output: one JSON object, top-level keys are registers (the checker knows these shapes)
```json
{
 "objects": [ {"id":"OBJ-0001","uuid":"...","name":"...","type":"processModel","purpose":"1-3 sentences","businessCapability":"CAP-A01 Name",
               "basis":{"purpose":"interpreted"},"evidence":"verbatim quote",
               "source":{"origin":"mcp","appianVersion":"...","versionId":"..."},"environmentSpecific":false} ],
 "entryPoints": [ {"objectId":"OBJ-0001","kind":"recordAction","actor":"who starts it, or UNKNOWN"} ],
 "unresolvedReferences": [ {"uuid":"...","foundIn":"OBJ-0001","probableType":"","reason":"associated-not-exported|outside-package|other-application|unresolved-name|other"} ],
 "capabilities": [ {"id":"CAP-A01","name":"","description":""} ],
 "businessRules": [ {"id":"BR-A01","statement":"business language","type":"validation|calculation|decision|routing|authorization|status-transition|data-constraint|integration-rule",
                     "values":"","objectIds":["OBJ-0001"],"location":"<model> / node <id> \"<name>\"","evidence":"verbatim quote","capabilityId":"CAP-A01"} ],
 "stateModels": [], "notStateful": [ {"item":"","reason":""} ],
 "candidateIssues": [ {"id":"LD-A01","type":"Defect Candidate","source":"suspicious-behavior","owner":"BusinessOwner","blocker":false,
                       "description":"what the system does today and why it looks wrong","evidence":"object, location, quote",
                       "components":[{"objectId":"OBJ-0001","specifics":""}],"category":"inconsistency","basis":"interpreted"},
                      {"id":"Q-A01","type":"Open Question","source":"intent-unknown","owner":"BusinessOwner","blocker":false,
                       "description":"one precise fact","evidence":"where you looked","components":[{"objectId":"OBJ-0001"}],"basis":"interpreted"} ],
 "executionPatterns": [ {"id":"EP-A01","kind":"cycle|mni|subprocess-repeat|timer|schedule|loop-ui|async-refresh|paging-batch|retry|reentry|idempotency|time-dependence|alert|notification|archiving|sla|export|audit|platform",
                         "objectIds":["OBJ-0001"],"where":"","driver":"","explanation":"","evidence":"verbatim quote","basis":"observed"} ],
 "testInputs": [ {"covers":"BR-A01","precondition":"","input":""} ],
 "patternCoverage": [ {"candidate":"PCD-OBJ-0001-1","result":"pattern","ref":"EP-A01","why":""} ],
 "itemCoverage": [ {"item":"BRC-0123","result":"rule","ref":"BR-A01","why":""} ],
 "nodeCoverage": [ {"objectId":"OBJ-0001","node":"12","result":"rule","ref":"BR-A01","why":""} ],
 "dismissedCandidates": [ {"candidateId":"BRC-0001","reason":""} ]
}
```
Leave a register out (or an empty list) when the batch has nothing for it; say why in a `"_note"` key. Do not compute `subtype`, `counts` or `status` (a script does).

## Reliability and change mode
Write the output atomically (`<name>.json.tmp`, check it, rename). A re-run overwrites your own file, never appends. If the dossier has a `changePlan`, analyse only what it names and keep every other record as it was (`agents/shared/change-mode.md`). Candidate issues (Open Question, Defect Candidate) follow `agents/shared/known-issue-handling.md`. Your `Q-`, `LD-` and `R-` ids are temporary local ids; the final `KI-` and `RK-` codes are allocated by the registry import, never by you.

## Check, then reply
Run exactly the checker command you were given (`tools/inv_check_pass.py`). It reports register counts, quotes verified x of y and the first errors. Reply in at most 15 lines: counts per register, candidates confirmed / dismissed / added, quotes verified, blocking candidate issues, the 3 most important findings, anything you could not decide. Do not paste file contents.
