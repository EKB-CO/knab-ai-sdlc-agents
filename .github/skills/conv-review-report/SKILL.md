---
name: conv-review-report
description: Independent evidence-backed review of converted units (and API and security review for backends), then a metrics-only report and final local checkpoint. Use for the review and report stages of any conversion slice.
---

# Review and report

## Stage `review` (owner `conv-reviewer`, read-only on the target)

Run it in a fresh session when you can, ideally with another model than the converter used, so it does not inherit the
converter's assumptions. It reads artifacts and code; it writes only under `.conversion/<slice>/review/`.

1. **Gather evidence per unit** ([context-review](references/context-review.md)): numbered source rows (`S1`, `S2`...) and
   target rows (`T1`...) with path, lines, a short excerpt, plus callers and imports, and the recorded decisions.
2. **Write findings**: title, detail, severity (`high`, `medium`, `low`), `fixable`, and the evidence ids it relies on.
   At most 8 per unit. A finding is **valid only if it cites at least one source row and one target row**; drop the rest.
3. **Backends also run** [API and security review](references/api-security-review.md): endpoint inventory of source and
   target, deterministic checks, and explanations of each endpoint and SQL statement.
4. **Check source integrity** with
   `node <conv-workflow>/scripts/source-integrity.mjs check .conversion/<slice> --source <source path>`. Record the
   result in `review/source-integrity.md`. Drift after oracle approval is a high finding unless the gate already
   accepted refreshing discovery/oracle or reduced confidence.
5. **Rank** findings by severity into `review/findings.md`. Fixable findings go back to the owning unit through
   `conv-convert-loop` for **one** checked repair per unit; a repair counts only if the unit check and the relevant
   oracle tests pass afterwards. High findings left open make the stage `warned` and are listed in the report.
   Critical or high security findings are also recorded as local release risks; fix before release or explicitly accept
   outside this local conversion workflow.
6. A bad or unusable review for a unit is reported as `review-failed` for that unit; do not invent findings.

## Stage `report` (owner `conv-reporter`)

Follow [report](references/report.md). Collect measured values into `metrics.json`, write `report.md` from it, run
`node <this skill>/scripts/check-report-numbers.mjs .conversion/<slice>/report.md .conversion/<slice>/metrics.json`
until it passes, check source integrity one last time, write `gates/final.md` as `auto-accepted` when checks pass or
`recorded` when warnings remain, and continue to `done`.

## Final checkpoint

The report completes the slice locally when `conv-state.mjs validate` passes. If a person later edits
`gates/final.md` to `changes-requested`, return to `convert` with the reviewer's comment (up to
`steps.review.redo_rounds`, default 3); reset `convert` and every later stage to `pending`.

## References

[context-review](references/context-review.md) · [api-security-review](references/api-security-review.md) ·
[report](references/report.md)
