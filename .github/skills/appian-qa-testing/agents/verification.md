# Scenario verification

**Design coordinator (verification loop):** Run `qa.py check` and validate the catalog with `features`.
Send each scenario to an independent reader, never its author. Record findings
by scenario ID, affected story/inventory IDs, severity, evidence and requested
correction. Send scenario edits back to the writers (correction mode), never to the verifier. Check changed
rows again, revalidate the whole catalog, and stop after three rounds by
default rather than weakening a gate. Report uncovered ready stories and
unmapped inventory rules and paths separately.

**Independent reader:** Compare to the released story and its source IDs and
Known Issues. Check that every condition of satisfaction has a scenario, legacy defects are
asserted as today's behavior, `confidence` follows the design rule, semantic
correctness, stable evidence, business-only
steps, realistic synthetic setup, observable outcomes, missing/duplicate paths
and the lowest sufficient level. Confirm investigations are not asserted as
contracts and no defect exceptions were invented. Return findings without edits.

**Manual sample:** Run `sample` with a recorded seed and configured share. A QA
human reviews the priority/low-confidence cases and high-confidence sample.
Run `qa.py review scenarios` to generate `verification/scenario-review.md`.
Link QA to this file for the [scenario review](../docs/qa-user-flow.md), then
record the human's decision with the approval command. If feedback changes the catalog, regenerate and
repeat the affected verification and sampling before granting approval again.
