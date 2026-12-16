# Execute, analyze, report

**Orchestrator:** Read [execution safety](../docs/rules/execution-safety.md).
Get explicit authorization before each execution or re-run. Check QG1
approval, confirm `qa.py automation` reports `approved`, and compute
`qa.py suite` before the run. Use the same verified catalog,
fixture revision and suite for both targets. Set `QA_APP`, `TARGET`, `QA_RUN`
(new ID), `QA_BASE_URL` (origin from `environments/<APP>.json`), `QA_RUN_APPROVED=yes`, and if
needed the approved role storage-state variable. Use `npm test` from
`<PROJECT>/qa` without extra selectors for a full reference. Do not enable
capture unless approved separately. Never extract or log auth.

Even when Playwright exits nonzero, normalize any JSON results:
`qa.py … results --run <id> --system <appian|java> --fixture <revision>
--environment <approved alias> --build <alias> --suite-hash <pre-run hash>`.
No JSON means a blocked run, not a pass. Keep raw JSON and Allure private.

**Failure analyst:** Review only sanitized evidence. Classify source failures
as `scenario-defect`, `automation-defect`, `environment-data`, or
`story-discrepancy`. Identify reproducible evidence, fixture, expected vs observed
and story/inventory/KI IDs. For target failures, use `behavior-mismatch` only
after excluding test/environment errors, or `platform-difference` with the
approved `differenceId`. Otherwise leave the difference unresolved. Return
review data to the orchestrator, not to BA directly.

**Orchestrator:** Save reviews as `runs/<id>/analysis.json` with `cases` keyed
by scenario ID. Include `kind`, `reviewedBy` and safe `evidence` references;
source discrepancy reviews also need `expected` and `observed`. `report --run`
writes the BA file as needed. Provide that path to BA; do not reconcile.
Route other failures to design, the automation review loop or QA environment owners and rerun
only with approval.

For comparison, show the selected [Appian reference review](../docs/qa-user-flow.md).
Record the human QA decision with the approval command, then run
`report --run <target-id> --reference <source-id>` (`--xlsx` optional) and
`handoff`. Call out unresolved cases, coverage gaps, visual/performance
reviews and unapproved gates. The approved reference run is the diagram's "frozen" test suite; do not label
the package accepted or the QG2 App Gate signed.
