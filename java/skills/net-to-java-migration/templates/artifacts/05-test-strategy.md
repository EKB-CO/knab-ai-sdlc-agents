# Test and parity strategy

## 1. Principles
How equivalence is defined for this system and the order of preference for methods.

## 2. Test levels
| Level | Scope | Tooling | Runs in | Naming |
|---|---|---|---|---|
| Unit | per component | JUnit 5, AssertJ, Mockito | Gradle `test` task | *Test |
| Integration | per boundary | Testcontainers, framework test slices | Gradle `integrationTest` task | *IT |
| Parity | per feature | golden master / contract | `integrationTest` or `test` | *ParityIT |
| Smoke | whole app | | | |

## 3. Test data
Sources, synthetic data approach, supplied recordings (golden masters) and their storage. The .NET app is never run.

## 4. Feature test matrix
| Feature | Method | Levels | Key scenarios | Ported .NET tests |
|---|---|---|---|---|
| F-001 | golden master | unit, parity | happy path; rule 2; error 400 | OrderTests.Rejects… |

## 5. Risky semantics to test explicitly
| Area | Risk | Test approach |
|---|---|---|
| Money | decimal rounding | |
| Dates | time zones, DST | |

## 6. Coverage policy
- Target: line coverage ≥ 90% (value in `migration.config.json`).
- Measured by JaCoCo (`jacocoTestCoverageVerification`) in `gradlew check`.
- Allowed exclusions (with reason):
  | Class or package | Reason |
  |---|---|
- CRAP: measured per method by the approved Gradle-compatible tool; threshold per `migration.config.json`.

## 7. Test environment
Containers, ports, startup, data reset, determinism (clocks, randomness).

## 8. Gaps and risks
| Feature | Gap | Evidence used instead | Approved by |
|---|---|---|---|
