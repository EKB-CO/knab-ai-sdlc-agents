# Stage 05: Test and parity strategy (qa-engineer)

Template: [test strategy](../../templates/artifacts/05-test-strategy.md). Output: `05-test-strategy/test-strategy.md`.

1. Choose the strongest feasible equivalence method per feature and record it: ported .NET test, golden master (needs safe reference runs per intake), contract test (OpenAPI/JSON schema/SQL results), specification test derived from inventory and requirements.
2. Define levels: unit per component, integration per boundary (database, HTTP, messaging), smoke. Keep the pyramid wide at the bottom. Tooling: JUnit 5, AssertJ, Mockito, Testcontainers; unit tests `*Test` via Gradle `test`, integration `*IT` via `integrationTest`.
3. Plan synthetic test data and golden-master capture/storage.
4. Build the feature test matrix: method, levels, key scenarios (happy path, each rule, each error path), ported tests.
5. Coverage policy: threshold, how measured, explicit exclusion list with reasons (generated code, entry-point class, pure config, trivial records). Unit tests must carry business logic because CRAP is unit-test based.
6. List risky semantics from [pitfalls](../pitfalls.md) needing explicit tests (rounding, dates/zones, culture, ordering, nulls, serialization).
7. Define the deterministic test environment and list gaps with the evidence used instead.

Do not write the tests (stage 06 plans them). Manual testing is not an equivalence method without an approved exception.
