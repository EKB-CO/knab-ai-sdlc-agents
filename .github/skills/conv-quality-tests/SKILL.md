---
name: conv-quality-tests
description: Run workspace-wide code quality checks on a converted target with bounded repair, then author unit and integration tests that prove each unit's acceptance criteria until the coverage target is met, quarantining tests that never pass. Use for the quality stage of any conversion slice.
---

# Code quality and unit tests

Stage `quality`, after `verify`. Owner for tests: `conv-test-author`. Evidence goes to `.conversion/<slice>/quality/`.
Commands and tools per stack: [quality gates](references/quality-gates.md).

## 1. Code quality

1. Run the autofixers first (frontend: `prettier --write`, `eslint --fix`, `stylelint --fix`; backend:
   `./gradlew spotlessApply`), then the checks on the whole target.
2. Route diagnostics you can attribute to a unit back to it and repair up to `steps.code_quality.repair_rounds` (3),
   rerunning the checks after each round. Skip the slow static analyzers (SpotBugs, PMD) between repair rounds and run
   them once at the end.
3. Record `quality/code-quality.md`: checks run, results, remaining diagnostics, every exemption from
   `gates.code_quality.disabled_rules` (exemptions appear in the report). Blocking mode: remaining failures
   prevent final approval. Never add suppressions, relax rules or widen exclusions to pass.

## 2. Unit and integration tests

Follow [test authoring](references/test-authoring.md). Summary: measure a baseline, then in rounds
(`steps.unit_tests.author_rounds` 3, `per_round` 4 units) pick the least-covered units that still have unproven
criteria, write tests named `AC<n>: ...` after the criteria in `test-plans/<unit>.json`, port the tests the oracle
stage classified `port`, run, repair (`repair_base_rounds` 5) and quarantine drafts that never pass. A round that
gains nothing moves to untried units and targets uncovered branches.

## 3. Coverage and measurement

`node <this skill>/scripts/coverage-summary.mjs --jacoco <xml> | --lcov <file> --min <profile min> --reject <profile reject>`
prints lines and branches per file and overall; the worse of the two counts. At least `gates.coverage.min` (profile
default 0.90) is met, at least `gates.coverage.reject` (0.85) is below target, lower is soft-rejected. Each file
under target is recorded with a reason (`framework-startup-file`, `no-passing-draft`, `tests-cover-too-little`,
`not-attempted`), its evidence and a remedy. Write `quality/coverage.json` and the baseline of the original
(`oracle/baseline.md`) side by side. CRAP: `--crap` gives an indication from JaCoCo; the project's approved
measurement decides the gate (`gates.crap`).

## Exit

`quality` is `passed` when code quality is clean, coverage is met and every `must` criterion is proven; `warned`
when only warn-mode gates or documented shortfalls remain; `failed` when a blocking gate fails. Say how many
criteria are proven (x of y). Never report coverage you did not measure.
