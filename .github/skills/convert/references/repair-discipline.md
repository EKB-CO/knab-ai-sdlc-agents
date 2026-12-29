# Repair discipline

Applies to every loop: unit conversion, compile and lint fixes, contract or behaviour fixes, test repair, review repair.
Limits come from the profile `steps:`; the numbers here are its defaults.

## The loop

1. Run the check that decides (compile, lint, test, replay). Capture the **exact** diagnostics, with file and line.
2. If the check passes, stop. Do not "improve" further.
3. Fix with the smallest change that addresses the diagnostics. Keep the change description in one line.
4. Rerun the same check. Record the attempt in `units.json`: attempt number, the one-line change, an error
   **signature** and the trimmed errors.
5. Repeat up to the round limit for that loop (`convert.fix_rounds` 5 for a unit, `verify.fix_rounds` 3 for
   contract replay, `verify.e2e_fix_rounds` 2 for behaviour routing, `code_quality.repair_rounds` 3).

## Never repeat yourself

Before each new attempt, read the earlier attempts of this unit. State in your own words why this change differs.
A change that equals an earlier failed one is not allowed. Show yourself at most the last three attempts in full.

## Error signature

The error code or rule id plus the normalised message: drop paths, line numbers, quoted identifiers and numbers.
Two attempts with the same signature mean the approach is wrong, not the details.

## Escalation ladder

- Two attempts with one approach, then change the approach (different construct, read a dependency's real API,
  look at the recorded example or the source again).
- The same signature twice in a row: change the approach at once.
- If the current model repeatedly fails, record the model limitation and continue only with a different repair
  approach. Do not pretend to have switched models.
- Still failing after the loop limit: set the unit `needs_human`, keep the last attempt and its errors, and
  continue with the other units. Never delete a failing unit's file to make a build pass.

## Specific rules

- Lint-only failures: run the project's autofix first (`eslint --fix`, `spotlessApply`, `stylelint --fix`); only
  then repair by hand.
- A failing test is a finding about the converted code unless the oracle itself is wrong. Oracle tests are changed
  only by the oracle stage, with a reason in `oracle/changes.md`.
- A test draft that never passes after `unit_tests.repair_base_rounds` rounds is moved to `quarantine/` with its last
  errors and is listed in the report. It does not count toward coverage.
- Stop repairing when a round gains nothing (same failures, same coverage). Move on when safe, otherwise block with
  the recorded reason.
- Compile errors in a caller file the unit may not change: say so in the next attempt and fix the unit's API, or
  record the conflict for the planner instead of editing the caller.
