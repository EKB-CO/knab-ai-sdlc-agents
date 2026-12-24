# Final verify (stage `final-verify`)

The same replay as [09-verify](09-verify.md), without repair. Its rules on tolerances, volatile fields and sign-in
evidence apply here too. Evidence goes to `final/`.

After review and unit tests: build the last state of the target, replay the oracle once, **change nothing**. Record
the result files in `final/` (see [replay](../references/replay.md)) and `final/result.md` with the build and suite logs trimmed to failures. This result is what the report
claims about behaviour. Backends: fill in `proof` for the ledger's functions, jobs and rules, then
`logic-ledger.mjs check .conversion/<slice> --stage final-verify` must find nothing. With a finished frontend and backend slice of the same application also serve the converted
Angular against the converted Spring jar and run the suite recorded on the original frontend; record
`combined` as `passed`, `failed` (needs human) or `skipped` with a reason (`no-partner`, `not-built`).
