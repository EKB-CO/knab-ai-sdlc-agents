# Scenario design

**Coordinator:** Confirm BA S8 approval with the user, record the decision
using `ba_state.py` and run `qa.py check` and `init`. Scope ready stories only;
report draft and ineligible stories as gaps. Allocate stable scenario IDs and
disjoint story batches. Give workers the released story text, relevant
inventory rules, transitions, test basis, personas and current KI references.
Workers return batches, never write the shared catalog. Assemble, run `features`,
then run the [verification loop](verification.md) on the catalog and its BA fingerprint.

**Writer:** Start with the story and its intent, not the raw export or a target
implementation. Use one concrete behavior per scenario, at the lowest viable level.
Include meaningful positive, negative, boundary, alternate path and role cases
where evidenced. Use synthetic fixture IDs and Given/When/Then in business terms,
with an observable outcome. Keep known source behavior unless the released
story says otherwise. Do not equate static export evidence with runtime proof;
mark unknown expectations as `investigate` with a safe observation criterion.
Never invent requirements, or generate step or driver code in this stage.

Map the released story sections:

| Story section | Scenarios |
|---|---|
| Conditions of satisfaction | At least one contract per condition, citing its register IDs; the main traceability unit. |
| Rules and data (`BR-`, `SM`/`TR`, `EP-`) | Boundary and negative cases for rules with values; one case per state transition incl. rejected ones. |
| Legacy defects (`KI-`) | Assert today's behavior as the condition states and tag the KI; never "fix" it in a scenario. |
| Open questions | `investigate` with an observation criterion, or `low` confidence when the expectation is still evidenced. |
| UI fidelity | Not BDD: list layout and format details as visual-review gaps; assert only business-visible outcomes. |
| Dependencies / external systems | Note the stub or precondition; unavailable integrations become gaps, not passes. |

By type: A (capability) covers the entry and end-to-end outcome once; B
(behavior) carries most flow and rule cases; C (data) covers validation,
constraints and record views; D (integration) covers the observable effect
of the exchange with stubbed partners.

Set `confidence` to `low` when the story or condition cites an open question,
a "NOT IN SOURCE" item, a generic persona remark, a blocker KI, or when the
expected value is inferred; otherwise `high`. Return the rows in the contract
schema plus a coverage note per story: conditions and inventory IDs without a
scenario, and why.

**Corrections:** Use verifier findings by scenario ID. Preserve unrelated rows
and IDs. If a fix requires BA judgment, stop the affected work and present
the evidence so BA can re-release; do not edit the story or registry.
