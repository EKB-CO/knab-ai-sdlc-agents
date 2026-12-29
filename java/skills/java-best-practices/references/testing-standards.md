# Testing standards

## Levels
- **Unit** (`*Test`): fast, no network/database/framework context unless testing wiring; Gradle `test` task.
- **Integration** (`*IT`): real database/HTTP/messaging via Testcontainers or framework test slices; separate `integrationTest` task wired into `check`.
- **Parity/characterization** (migrated or legacy-behaviour code): assert the same result as the original system for recorded inputs, following the project's test strategy.
- Test at the lowest level that proves the behaviour; keep the pyramid wide at the bottom.

## Tooling defaults
JUnit 5, AssertJ, Mockito for external collaborators only, Testcontainers for infrastructure, WireMock for HTTP. Do not mock the unit under test or types you own and can use directly.

## Writing tests
- Name tests after behaviour (`rejectsOrderWhenStockIsInsufficient`); arrange-act-assert; one behaviour per test; no loops/conditionals in tests (use parameterised tests for case tables).
- Deterministic: inject `Clock` and random/id sources; no sleeps; no order dependence or shared mutable state.
- Test data lives beside tests as builders or small fixtures; checked-in golden-master files note how they were produced. Test data is synthetic.
- Preserve scenario names when porting existing tests so they stay traceable.

## Coverage and CRAP
- The coverage floor is the project's configured value (migration default: 0.90 line coverage; otherwise the project's own gate), enforced by Gradle JaCoCo verification in `check`.
- Allowed exclusions: generated code, the entry-point class, pure configuration classes without logic, trivial records; each listed with a reason.
- Never raise coverage with assertion-free tests: a test that cannot fail is a defect.
- Per-method CRAP is measured from unit-test coverage: put business logic where unit tests reach it.
