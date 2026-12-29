# Review (stage `review`)

Read-only on the target. Owner: `conv-reviewer`.

Run it in a fresh session when you can, ideally with another model than the converter used, so it does not inherit the
converter's assumptions. It reads artifacts and code; it writes only under `.conversion/<slice>/review/`.

1. **Gather evidence per unit** ([context-review](../references/context-review.md)): numbered source rows (`S1`, `S2`...) and
   target rows (`T1`...) with path, lines, a short excerpt, plus callers and imports, and the recorded decisions.
2. **Write findings**: title, detail, severity (`high`, `medium`, `low`), `fixable`, and the evidence ids it relies on.
   At most 8 per unit. A finding is **valid only if it cites at least one source row and one target row**; drop the rest.
3. **Backends also run** [API and security review](../references/api-security-review.md): endpoint inventory of source and
   target, deterministic checks, and explanations of each endpoint and SQL statement.
   **Function by function**: for every `function`, `job` and `rule` in `ledger.json`, put the source and its `target` side by
   side and compare conditions, constants, rounding, order of checks, messages, writes, transactions and locks. Something
   lost is a `high` finding. Judge the exclusions too: is `framework` or `unused` true?
4. **Check source integrity** with
   `node <skill>/scripts/source-integrity.mjs check .conversion/<slice> --source <source path>`. Record the
   result in `review/source-integrity.md`. Drift after the oracle checkpoint is a high finding unless the gate already
   accepted refreshing discovery/oracle or reduced confidence.
5. **Rank** findings by severity into `review/findings.md`. Fixable findings go back to the owning unit through
   `stages/08-convert.md` for **one** checked repair per unit; a repair counts only if the unit check and the relevant
   oracle tests pass afterwards. High findings left open make the stage `warned` and are listed in the report.
   Critical or high security findings are also recorded as local release risks; fix before release or explicitly accept
   outside this local conversion workflow.
6. A bad or unusable review for a unit is reported as `review-failed` for that unit; do not invent findings.

## References

[context-review](../references/context-review.md) · [api-security-review](../references/api-security-review.md)
