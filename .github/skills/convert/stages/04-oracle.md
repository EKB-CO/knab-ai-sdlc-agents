# Quality oracle

Stage `oracle`. The oracle is the set of tests that decides whether the conversion is correct. It exists before the
first converter runs. You own it; converters may not change it.

**`dotnet-spring`:** the original is never started. Skip steps 1 and 3 and the runs of step 4, never run `dotnet`, and follow
`<spring>/sources/dotnet/oracle.md`: recordings first, then the C# code. Steps 2, 5 and 6 and the ledger check apply.

1. **Prepare a working copy of the original** that the oracle can run against (a copy or worktree; the original tree
   stays untouched). Record the path, versions and commands in `oracle/README.md`. Install dependencies with the
   project's own tool and frozen lockfile. Use the container and scratch services from
   `docker/compose.scratch.yaml` when available; never use the application's real database.
2. **Inventory and assess existing tests** (unit, integration, e2e): framework, what each covers, subject file.
   Apply the flags and the `port` / `drop` / `flag` classification in [test-assessment](../references/test-assessment.md).
   Write `oracle/test-assessment.md`.
3. **Run them on the original** `gates.original_tests.stability_runs` times (default 3). Record passed, failed, skipped,
   flaky (differing results) and a coverage baseline. An app with no tests has 0% baseline; say so. If tests
   cannot run, record why (`oracle/baseline.md`) and continue with the capture.
4. **Capture the oracle for the kind.** Follow `sources/<source>/oracle.md` (`react` or `appian-ui`), for Spring kinds
   `<spring>/sources/<source>/oracle.md` (`node`, `dotnet` or `appian-logic`).
   Backends that start here use the scripts of [replay](../references/replay.md), which also list source lines and
   planted bugs that no scenario notices.
   Run the captured suite on the original `gates.behaviour.stability_runs` times (default 3) on fresh state. Keep
   broken and flaky tests in `oracle/manifest.json` marked `excluded` with the reason; only stable ones verify.
   Backends: `logic-ledger.mjs check .conversion/<slice> --stage oracle` names every endpoint without a recorded request
   and every error message no answer shows. Add scenarios for them. `not_recorded` is for what cannot be provoked from
   outside, such as a race or an internal error; a test proves it later.
5. **Check the floor** ([oracle-gates](../references/oracle-gates.md)): every route or endpoint in scope has a stable
   test, every API call the source makes is exercised, at least one error answer is covered, and each form or writing
   endpoint has an accepting and a rejecting case. List gaps as `suite_floor_gaps`; they are a warning in
   the checkpoint and the report.
6. **Write the checkpoint.** Create `gates/oracle.md` from the gate template with the evidence in reading order,
   skipped/mocked inputs and open risks. Set `status: auto-accepted` when the oracle is stable, or `status: recorded`
   when the oracle is usable with warnings. Set `oracle` `passed` (or `warned` with gaps) and continue.

## Separation of duties

- Converters and test authors may not edit oracle files. Only this stage does, and each change after the checkpoint
  goes to `oracle/changes.md` with a reason.
- Never weaken the oracle to make a conversion pass: no deleted assertions, widened tolerances or skipped tests
  without a logged reason and evidence.
- Add `data-testid` attributes only in the oracle's working copy of the original, never in the source tree, and
  record each in `oracle/testids.md`. The converter must keep them.
- Never record secrets: mask tokens, cookies, authorization headers and personal data in captured traffic and
  screenshots (`${REDACTED}`); use synthetic data.

## References

- [Test assessment](../references/test-assessment.md): flags, classification, intent not syntax, test strategy.
- [Oracle gate contents and floor](../references/oracle-gates.md).
- [Recording an original you cannot start](../references/external-recording.md): HAR and live recording for .NET and Appian.
