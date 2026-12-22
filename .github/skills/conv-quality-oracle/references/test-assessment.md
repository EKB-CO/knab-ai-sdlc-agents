# Test assessment

Assess each existing test of the slice's subject files. Flag, do not copy blindly.

## Flags

- `no_assertions`: the body calls code and asserts nothing.
- `trivial_assertion`: `expect(true).toBe(true)`, only `toBeDefined()`.
- `skipped_or_focused`: `.skip`, `.only`, `xit`, `[Ignore]`, `@Disabled`, commented-out tests.
- `snapshot_only`: only snapshot comparisons, no behavioural assertion.
- `mocks_unit_under_test`: the tested module itself is mocked.
- `implementation_coupled`: asserts hook internals, private methods or call counts of internals.
- `fails_on_original`: fails on the original (app bug or stale test). Record, do not fix the source.
- `flaky`: differing results across the stability runs, or time, order or network dependent.
- `weak_by_mutation`: passes although the code is broken (see below).

## Classification, one per test, with a reason

- `port`: describes behaviour a rewrite must keep. The unit-test author translates it later.
- `drop`: implementation-specific. A reason is required.
- `flag`: record as a local risk with the default action used.

Translate intent, not syntax. Examples: Jest or Vitest with React Testing Library becomes an Angular TestBed
spec; Jest with supertest becomes a JUnit 5 MockMvc test on Testcontainers Postgres; xUnit becomes JUnit 5.

## Mutation sampling (optional, gate mode `warn`)

For each subject file with tests, at most `gates.mutation.mutants_per_file` (default 6) small deliberate bugs:
swap an operator, flip a boolean, change a number or string, remove a negation, call or return. Apply one at a time,
run only the related passing tests, restore the file. A test that ran against at least two mutants and caught none is
`weak_by_mutation` and is classified `flag`. Always restore the file and verify with `git diff` that nothing is left.
Skip, with a reason, when the slice is large; report the sample size.

## Strategy output (`oracle/test-assessment.md`)

A table per subject file: test name, framework, flags, classification, reason. Then: coverage gaps (source files
without tests), the e2e flows that must exist, the coverage target for the converted slice (`gates.coverage.min`)
and which tests the unit-test author should port. Acceptance criteria per unit are written later by the planner.
