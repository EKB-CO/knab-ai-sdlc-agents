# Assessment methodology: current approach and suggestions, for human review

Date: 2026-12-11. Status: **ON HOLD. Not used by any agent until a human has reviewed it.**

This file records how the BA agents and their tools assessed risk, complexity, priority, impact, disposition and confidence **up to today**, and what I would suggest instead. The lead BA decided on 2026-12-11 (plan decision D29, D30) that all of this logic is removed from the agents. The agents document the legacy logic as it is. They make no guess about what to migrate or how, and they do not rate anything.

Nothing in this file is an instruction to an agent.

**Memo text for the agent files** (the same wording everywhere an assessment step used to be, for example Pass 8, the analyzer table rows for risk and impact, the verification coordinator's confidence rule):

> `<assessment>` logic will be added after human review; inform the user when you are running without this logic.

Replace `<assessment>` with the word that fits the place (risk, complexity, priority, impact, disposition, confidence).

**Basis of this file.** I read `tools/inv_assess.py`, `tools/inv_derive.py`, `tools/inv_common.py` (`recompute_summary`, `assessment_of`), `tools/build_report.py` (grep of its assessment uses, not the whole file), `agents/appian-inventory/passes/pass-8-9-target-tests-gate.md`, `pass-3-logic.md` (risk lines), the schema (`inventory-schema.md`, `inventory.schema.json`), the analyzer, the subagent brief, and the verification coordinator's Pass 5. I did not read the other tools end to end. Numbers from the two samples (ICP, OF) come from the field-decision workbook.

---

## 1. Summary of what exists

| # | What | Computed or written by | Where it lands |
|---|---|---|---|
| 1 | Object complexity S / M / L / XL and its `drivers` | `tools/inv_assess.py` drafts it by rule; the agent reviews (Pass 8) | `objects[].assessment`, `summary.complexity`, report, xlsx |
| 2 | Object disposition (migrate, clarify, retire; redesign and replace-with-platform in the guide) | `inv_assess.py`; the guide adds two more values for the agent | `objects[].assessment.disposition`, `summary.disposition`, criteria 2.1 |
| 3 | `scopeDecision {decision, approver, date}` | default `tbd` set by `inv_derive.py`; humans were meant to fill it | `objects[].scopeDecision` |
| 4 | `metrics` (`ruleInputs`, `fanIn`, `fanOut`, `nodes`, `expressionChars`) | counts by `inv_derive.py`; `expressionChars` is declared in the schema but nothing writes it | `objects[].metrics` |
| 5 | Defect `impact` H / M / L | the writer model (Pass 3) | `legacyDefects[].impact`, test basis priority, risk register, report |
| 6 | `executionPatterns[].risk` H / M / L | the writer model (Pass 3d) | test basis priority, complexity raise, risk register |
| 7 | `stateModels[].risk` and `riskReason` | the writer model (Pass 3) | test basis priority, report ordering |
| 8 | `couplings[].risk` | `inv_derive.py` by rule | report |
| 9 | `risks[]` register with `impact` and `mitigation` | `inv_assess.py` drafts it | report, summary count |
| 10 | Test basis `priority` H / M / L | `inv_derive.py` by lookup tables | `testBasis[].priority`, report ordering |
| 11 | `summary` figures | `inv_common.recompute_summary` | `summary` block, report |
| 12 | `confidence` confirmed / inferred (objects, business rules, execution patterns; personas also carry one) | written by the model | story-confidence rule, xlsx |
| 13 | Story confidence (low / high) and the quality-control sample | working rule in the verification coordinator, Pass 5 | `sample.json` |

---

## 2. Complexity (S / M / L / XL) and `drivers`

**Where.** Two places that do not fully agree. `inv_assess.py` drafts it for every object. The Pass 8 guide describes a wider rubric that the agent applies when reviewing.

**Script rule (`inv_assess.py`).**

| Object type | Starting level |
|---|---|
| constant, folder, rulesFolder, processModelFolder, application, connectedSystem, group, document | S |
| expressionRule | S if fewer than 2000 expression characters and at most 2 business rules; M if fewer than 8000 and at most 6; otherwise L |
| interface | M if fewer than 8000 characters and at most 8 rules; L if fewer than 20000; otherwise XL |
| processModel | M if at most 10 nodes and no timers; otherwise L |
| recordType | L if it has record actions or related actions, or 3 or more rules; otherwise M |
| integration and every other type | M |

Adjustments after the starting level:
- A repetition pattern (`mni`, `cycle`, `loop-ui`, `subprocess-repeat`) lifts the level to at least L.
- One High-impact defect or one High-risk execution pattern on the object raises it by one level.
- `drivers` collects short strings: character count, node count, rule count, "repetition in execution", the High-risk item ids, "N suspected defects" when 4 or more.

**Guide rubric (Pass 8).** S: simple constant or type, rule under 20 lines, no external calls, no state. M: form or grid with validations, branching rule, process up to 10 nodes, one lane, no timers. L: many conditional sections, several gateways, lanes, subprocesses or timers, integration with transformations, record type with actions and security rules, object that writes a state field. XL: multiple-instance or looping execution, escalations, dynamic rule invocation, heavy plugin use, cross-application dependencies, hidden couplings, unclear logic, any object tied to a High-risk state machine, race or bypass. "Raise one level when the object carries a High-risk defect or pattern, or when logic is spread over several layers. Lower never."

**Known weaknesses.**
1. **The inputs do not exist.** `metrics.expressionChars` is in the schema but no tool writes it. In both samples it is missing, so the interface and rule thresholds above never fire. Every interface falls to M, every expression rule to S.
2. **The script and the guide differ.** The script uses character counts and rule counts; the guide uses structure words ("many conditional sections", "heavy plugin usage", "unclear logic") that no script can evaluate. "Unclear or undocumented logic" is a judgment about the reader, not about the object.
3. **Circular input.** Complexity is raised by defect impact and pattern risk, which are themselves model judgments (sections 5 and 6). A judgment feeds a score.
4. **The thresholds are unpublished and untested.** 2000 and 8000 characters have no stated source. Nobody has compared the levels with real effort.
5. **No consumer.** Only the report and the xlsx display it. No story agent, verifier or validator check reads it, and the decision was that no downstream agent needs it.
6. **It mixes size with risk.** "How big is this object" and "how dangerous is it" are two questions; one letter answers both.

**Suggestions for a better method (if the BAs want a complexity indicator later).**
- Report **facts, not a letter.** For each object: node count, rule inputs, number of business rules citing it, fan-in, fan-out, number of writes to data, number of external calls, number of distinct data entities touched, nesting depth of child interfaces. All are countable from the export or the dependency graph and already partly exist (`metrics`).
- If a letter is wanted, derive it by script from those facts with **published thresholds** in one table, and print the threshold next to the value in the report, so a reader can see why. Calibrate the thresholds on a few real applications with the BAs, and record the date and the sample.
- Fix the missing input: measure expression length in the parser (`inv_parse.py`), or drop the rule that uses it.
- Never raise the level for a defect or a risk. Show those separately.

---

## 3. Disposition

**Where.** `inv_assess.py` writes `migrate`, `clarify` or `retire`. The Pass 8 guide lists five values (`migrate`, `redesign`, `replace-with-platform`, `retire`, `clarify`).

**Script rule.** Default `migrate`. If a blocking open question names the object: `clarify`. Else if the object's status is `unreferenced`: `retire`, with the driver "needs Business Owner confirmation".

**Consumers found.** The coverage rule in the story agents (only `migrate` and `redesign` objects need a story) and criteria 2.1 (a value on every object). The report and the xlsx show it.

**Known weaknesses.**
1. It makes a **scope decision** for the client. The classification document already says scope decisions belong to backlog grooming, not to agents.
2. `redesign` and `replace-with-platform` need knowledge of the target platform. The inventory is meant to be technology-agnostic.
3. `retire` rests on `status: unreferenced`, which only says nobody references the object in this application. Entry points that the export cannot show (an external caller, a scheduled trigger outside the package) are invisible.
4. The default `migrate` hides the cases where nobody decided anything.
5. Combined with the story coverage rule, a wrong `retire` removes an object from the stories silently.

**Decision 2026-12-11.** Removed. Every object needs story coverage (criteria 2.1 becomes "every object is covered"). Scope questions go to the client through Known Issues of source "scope undecided", not through a field.

**Suggestion if ever wanted.** Keep scope as a human-only record outside the inventory (for example in the registry as a decision with approver and date). Agents never write it.

---

## 4. Scope decision, metrics, summary

- `scopeDecision`: set to `{tbd, "", ""}` by `inv_derive.py` on every object. In both samples nobody changed it. It has no reader. Removed (D29).
- `metrics`: `ruleInputs`, `fanIn`, `fanOut` and `nodes` are plain counts. **They are facts, and they are not assessment.** `fanIn` and `fanOut` equal the lengths of `dependents` and `precedents`. They stay as derived fields (D41). `expressionChars` is the missing input described in section 2; it goes with complexity.
- `summary` (`recompute_summary`): counts of objects, rules, state machines, defects, questions, edges, personas, capabilities, journeys, risks, and distributions `complexity`, `disposition`, `status`. The counts stay. `complexity`, `disposition` and `risks` are removed with their sources. The Known Issue counts will be computed from the registry.

---

## 5. Defect impact (H / M / L)

**Where.** Written by the model in Pass 3 (`legacyDefects[].impact`). Pass 3 gives no scale for it. It is used by `inv_assess.py` (raises complexity, creates risk entries), `inv_derive.py` (becomes the test basis priority of the defect), and the report (defects grouped as High, Medium, Low impact).

**Known weaknesses.**
1. No definition. "Impact" can mean the effect on the business, on data, on users or on the migration.
2. It is the writer's guess about consequences the writer cannot see, because the inventory has no volumes, no money values and no knowledge of how often the path runs.
3. It orders the review, so it decides which defects get attention first. A wrong H or L steers the BA's time.
4. It drives three other judgments (complexity, risk register, test priority).

**Decision 2026-12-11.** Removed with `lookedIn`. The Known Issue keeps its description, evidence, category (kept, interpreted), source, owner and blocker.

**Suggestion.** Order defects by **observable facts**: how many objects cite it, whether it is on a path that writes data, whether it touches a security rule (the category `security`), whether a Known Issue group links it to others. If the BAs want an impact rating, it is the client's: BusinessOwner rates a Legacy Defect when approving it (name and date already recorded), not the agent.

---

## 6. Risk: execution patterns, state models, couplings, the risks register

**Execution pattern `risk`.** Written by the model. Guide rule (Pass 3d): "silent truncation by a default limit and any write inside a loop are High unless proven bounded." No rule for M and L.

**State model `risk` and `riskReason`.** Written by the model. Guide rule (Pass 3): High if the machine touches money, eligibility, health or compliance data, authorization, or a bypass or race was found; Medium if spread across layers or has dead ends; Low if local UI state only.

**Coupling `risk`.** `inv_derive.py`: an entity (table) with 2 or more writers and 2 or more readers is H; any other entity or folder is M; shared constant or group is L.

**Risks register (`risks[]`).** `inv_assess.py` drafts one entry for every High-impact defect, every High-risk pattern and every blocking open question, each with a `mitigation` ("Preserve legacy behavior; verify before sign-off", "Cover in the test basis", "Answer by <owner> before the scope is fixed").

**Known weaknesses.**
1. "Money, eligibility, health, compliance" need business knowledge; the model recognizes them only by names.
2. The coupling rule is mechanical, but its levels are conventions, and "constant or group" is always L without a reason.
3. The register copies fields that already exist (defects, patterns, questions) and adds a rating. It holds no new fact.
4. `mitigation` is a recommendation. Agent rule 11 forbids recommendations.
5. Blocking open questions are already tracked as Known Issues with a blocker flag; a second register double counts them.

**Decision 2026-12-11 (D34).** The inventory's risk fields and register are removed, and so is mitigation. A new **Risk Register** sheet in the project-level Known Issues registry carries the factual part: code RK-001, description, evidence, components, related Known Issues, source, basis. No severity, likelihood, priority or mitigation.

**Suggestions.**
- State each risk as **a fact plus its consequence in plain words** ("a write inside a loop with no stated bound"), with the evidence quote, and let the reader judge.
- Where rules are needed (for example "write inside a loop with no bound"), put them in **one published detector table** with a name, a condition on observable data, and the rule's origin. `inv_detect.py` already finds pattern candidates; its output can seed the register without any rating.
- Coupling facts (writers, readers, medium) stay as facts; the H / M / L letter goes.
- If ratings are added later, use two separate axes with defined scales (likelihood, consequence), set by the BusinessOwner or a named reviewer, and record who set them.

---

## 7. Test basis priority

**Where.** `inv_derive.py` sets `priority` for each test basis entry by lookup:

| Source | Priority |
|---|---|
| business rule | by rule type: status-transition, routing, integration-rule = H; authorization, decision, calculation, data-constraint = M; validation = L |
| state transition | the state machine's `risk` |
| execution pattern | the pattern's `risk` |
| external interface | H when the error handling text contains "None"; otherwise M |
| legacy defect | the defect's `impact` |
| role x action row | M |

The Pass 8b guide says "H/M/L by business risk (money, eligibility, personal or compliance data, authorization, bypass or race found = H)".

**Known weaknesses.**
1. It inherits every weakness above (risk and impact are model judgments).
2. The external-interface rule keys on the literal text "None" in a free-text field.
3. The guide's definition (money, eligibility ...) and the script's tables do not match.
4. A test order should follow the migration's risk, which only the client knows.

**Decision 2026-12-11 (D32).** `priority` is dropped. **`precondition` stays**: it is a test setup fact taken from the observed condition, not an assessment.

**Suggestion.** QA orders tests. If an order is wanted, derive it from facts the test already carries (which type of source it covers, whether it touches a write, whether it is a Legacy Defect) and label it as a suggestion. Final order is a QA decision.

---

## 8. Confidence (objects, personas, business rules, execution patterns)

**Where.** The model writes `confidence: confirmed | inferred` on objects (schema: required), business rules, execution patterns, and personas carry one too. The subagent brief says: "Inference gets `confidence: inferred` and a reason in `notes`." `inv_assess.py` writes `confidence: draft` on every assessment entry.

**Consumers.**
- The verification coordinator's story-confidence working rule (Pass 5): a story is low confidence if it cites an open Open Question or Defect Candidate, carries a Medium or High finding of this round, has a source object whose inventory record has `confidence: inferred`, or its size label was corrected.
- The xlsx (Business Rules sheet shows confidence), the report.

**Known weaknesses.**
1. **It is self-graded.** The model that made the statement says how sure it is. A model is rarely wrong in a way it knows about.
2. **No evidence.** In ICP all 93 objects are `confirmed`; the field carries no information.
3. The two words mix three things: the fact is read from metadata, the fact was computed, and the fact is a guess.
4. The story rule counts an object as inferred only if the inventory said so, so a quiet inference passes as high confidence.
5. The story-confidence rule is a working stand-in for a definition the Lead BA has not given (open question 16).

**Decision 2026-12-11 (D30).** `confidence` is dropped everywhere. It is replaced by a **two-level basis tag**:
- **Field level**, declared once in the schema and shown in Excel as a coloured column header band with a legend: Observed (read from export or MCP), Derived (computed by script from observed data), Interpreted (written by the model).
- **Record level**, only where the origin of one field can vary (for example a subtype read from metadata versus deduced) or where the content is interpreted. Interpreted content must carry an evidence quote or point to observed or derived items.

The story-confidence rule input "uses an object recorded as inferred" becomes **"cites interpreted content without evidence"**.

**Suggestions.**
- Measure, do not self-grade: a quote check by script (`inv_evidence_check.py` already opens the source and compares quotes). A statement whose quote passes is **checked**; one whose quote fails or is missing is **unsupported**. That is observable.
- Define story confidence from facts the process already has: open Known Issues cited, findings of the verification round, share of interpreted statements without a passing quote, corrections by the verifiers. Publish the thresholds. This is the answer to open question 16.
- Measure the error rate per stratum (story type A to D, application) in the manual sample before shrinking the sample size. A global accuracy number can hide a weak stratum.
- Record who or what produced each interpreted statement (model run id), so that an error found later can be traced to a run.

---

## 9. What each decision did to the files and tools (specification only)

Nothing in `tools/`, the schema, the pass guides or the agents was changed by this document. When the lead BA gives the go, the changes are:

| File | Change |
|---|---|
| `tools/inv_assess.py` | Remove (or keep unused). It writes assessment and the risks register only. |
| `tools/inv_derive.py` | Remove the `scopeDecision` default, the risk rule for couplings, the `PRIO_BR` table and priority for test basis. Invert the test basis build: it should read the test basis `input` the model writes, not `testHint`. |
| `tools/inv_common.py` | `recompute_summary` loses `complexity`, `disposition`, `risks`. `assessment_of` is no longer needed. |
| `tools/build_report.py` | Remove the complexity and disposition tables, risk and impact orderings, priority ordering, the PII and Disposition columns. |
| Pass 8 and 8b guides | Pass 8 replaced by the memo text; Pass 8b loses `priority`. |
| Schema | Remove `assessment`, `scopeDecision`, `confidence`, `impact`, `risk`, `riskReason`, `risks`, `metrics.expressionChars`; add the basis tags. Version 3.0. |
| Verification criteria | 2.1 changes to "every object is covered". The confidence rule input changes. |

---

## 10. For the review: questions

1. Does the BA team want any complexity or effort indicator at all, and if so, as facts (section 2) or as a letter?
2. Who rates a Legacy Defect's impact, if anyone: the BusinessOwner at approval?
3. Should test ordering exist in the inventory, or only in QA's plan?
4. Which definition of story confidence do you accept (section 8), so that open question 16 can close?
5. Should the Risk Register ever carry ratings, and who would set them?
