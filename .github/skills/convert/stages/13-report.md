# Report (stage `report`)

Owner: `conv-reporter`.

Follow [report](../references/report-format.md). Backends: take the `logic` section from
`node <skill>/scripts/logic-ledger.mjs summary .conversion/<slice>`. Collect measured values into `metrics.json`, write `report.md` from it, run
`node <skill>/scripts/check-report-numbers.mjs .conversion/<slice>/report.md .conversion/<slice>/metrics.json`
until it passes, check source integrity one last time, write `gates/final.md` as `auto-accepted` when checks pass or
`recorded` when warnings remain, and continue to `done`.

## Final checkpoint

The report completes the slice locally when `conv-state.mjs validate` passes. If a person later edits
`gates/final.md` to `changes-requested`, return to `convert` with the reviewer's comment (up to
`steps.review.redo_rounds`, default 3); reset `convert` and every later stage to `pending`.
