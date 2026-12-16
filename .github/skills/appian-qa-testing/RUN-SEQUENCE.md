# Interactive run sequence

Use `python3 -I <skill>/tools/qa.py --project <PROJECT> --app <APP> <command>`
(`python3 <skill>/tools/qa.py` for optional XLSX with `openpyxl`). Read command
help before use. `check` returns the input fingerprint and eligible IDs; it
does not replace confirmation of BA release. Open one QA `ba_state.py` run per
stage, use `reconcile` before resuming, record decisions, and unlock when done.
No headless runner is involved.

| Stage | Owner | Exit/handoff |
|---|---|---|
| Q0 | Design coordinator | BA confirms S8; `check` passes, `init` scaffolds. |
| Q1 | Design coordinator | `scenarios.json`, `features`; unresolved evidence marked investigate. |
| Q2 | Design coordinator + independent verifiers | Independent review, bounded fix loop (default three), findings closed. |
| Q3 | QA human | `sample --seed <seed> --share 0.05`; QA signs the exact catalog for QG1. |
| Q4 | Automation engineer | Shared steps and system adapters; both systems typecheck/generate/list. |
| Q4a | Automation reviewer, QA human | Independent review, rework loop (default three rounds), human approval of the suite fingerprint; `automation` reports `approved`. |
| Q5 | Execution orchestrator | Authorized Appian run, failure analysis and BA handoff or fix/rerun. |
| Q6 | Execution orchestrator | QA-selected stable source reference, authorized target run and comparison. |
| Q7 | Execution orchestrator | Execution, traceability, status and completion reports. |
| Q8 | Execution orchestrator | Sidecar QA handoff and explicit gaps, not project acceptance. |

If BA re-releases input, `check` returns a new fingerprint. Inspect the changes,
update only affected scenarios and re-verify before regenerating and re-running.
Use a new run ID for each attempt; never overwrite a previous result.
