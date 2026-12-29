# Stage 10: Handover (technical-lead; qa, architect, devops support)

Templates: [parity report](../../templates/artifacts/10-parity-report.md). Output: `10-handover/parity-report.md`, `10-handover/runbook.md`.

Precondition: implementation, format and quality are complete at project scope; all tasks done.
1. Parity report: per feature the component, task(s), proving tests (names), method, whether the expected values were observed or derived from code, and status (`proven`, `proven-with-deviation`, `unproven`).
2. Summarise deviations with reason and approver; unapproved deviations are findings.
3. Open items: unresolved questions, accepted risks, approved quality exceptions, known gaps, follow-ups (outside migration scope).
4. Reconcile the built system with `04-architecture`; update documents to describe what exists.
5. Runbook: prerequisites; build/test/run locally with the Gradle Wrapper; configuration and environment variables; quality gate commands; infrastructure layout and plan/apply procedure; CI; health, logging, metrics; troubleshooting.
6. Re-run the final build and quality checks, from a clean checkout where possible; record results and commit.
7. Present for acceptance; a human closes the migration. Never declare parity without a demonstrating test; add no new work.
