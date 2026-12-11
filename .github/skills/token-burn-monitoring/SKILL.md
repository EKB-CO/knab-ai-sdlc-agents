---
name: token-burn-monitoring
description: Diagnose factory runs that consume requests/tokens without producing required stage outputs, and design deterministic observation, loop guards and scoped containment. Use for no-progress/rework/provider storms, not to classify high successful spend as a defect.
---

# Token burn without landing

1. Establish stage landing contract, code/input revisions, run history and supported
   usage provenance. Missing telemetry is unavailable, not zero consumption.
2. Read [monitoring reference](references/monitoring.md) when designing detectors
   or analyzing strikes. Reference fa ledgers/thresholds are not native Copilot facts.
3. Correlate repeated runs with actual outputs, commits/reviews and current
   lifecycle state. A long expensive run that satisfies its contract is not
   automatically a burn defect.
4. Propose deterministic report-only predicates and project-measured thresholds.
   AI analysis consumes bounded evidence, not unbounded fresh run exploration.
5. Save evidence, uncertainty, containment/resume proposal and headless tests.
   No local dmtools, label changes, job cancellation or live guard enabling
   without explicit authorization.

Output: no-progress/integrity findings, observed coverage, detector/guard proposal
and scoped authorized recovery plan. Use `token-spend-tracking` for budget/cost
analysis rather than conflating spend and missing results.
