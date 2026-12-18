# Quality gates and testability requirements

Applies to stages 04, 05, 07, 08, 09 and 10. Values come from `migration.config.json`
(`quality.*`), approved at intake. Defaults below are proposals until stage 00 is approved.

## Gates per project

| Gate | Java (`<javaTarget>`) | Angular (`<angularTarget>`) |
|---|---|---|
| Build | `./gradlew check` (Windows `.\gradlew.bat check`) green | `ng build` and `ng test --watch=false --code-coverage` green |
| Coverage | JaCoCo line coverage >= `quality.coverage.minimum` (0.90), enforced by the Gradle `jacocoTestCoverageVerification` rule | Istanbul line coverage >= same minimum (Karma or Jest, per `target.angular.unitRunner`) |
| CRAP | per-method CRAP <= `quality.crap.threshold` (8.0) using the approved Gradle-compatible measurement | per-function CRAP <= same threshold using the approved Angular-compatible measurement |
| Format | Spotless with google-java-format, check clean | Prettier + ESLint clean |
| E2E | Gradle integration tests (`*IT`, Testcontainers where the strategy says so) | Playwright against the running stack (mock first, real service after the swap) |
| Visual | - | `verify-report.json`/`diff-report.json` verdict PASS, or PASS_WITH_GAPS with gaps recorded as deviations, at the interface's assigned tier (Tier A: structural only; Tier B: structural + region screenshot diff, thresholds `quality.visualDiff`) |
| Security | no open CRITICAL/HIGH review finding | same |

- The Java build tool is **Gradle** through the committed Wrapper. Never introduce Maven.
  `crap4java` is Maven-only and is **not** used; an approved Gradle-compatible and an
  Angular-compatible CRAP measurement must exist (for example a Gradle task or script that
  combines the JaCoCo XML report with per-method cyclomatic complexity); the concrete tool is
  a project decision recorded at intake. Missing measurement is `blocked`, not waived.
- Coverage counts unit and integration tests together; CRAP uses **unit-test** coverage
  only, so business logic must be reachable by unit tests.
- Allowed coverage exclusions: generated code, the application entry point, pure
  configuration classes without logic, trivial records/DTOs, copied Appian Style Library files
  (never edited). Each exclusion is listed with a reason in the test strategy.
- Scope: stage 07 tasks run the gates on changed files before reporting done; stage 09 runs
  them for the whole project and creates remediation tasks on failure (loop back to 07,
  then repeat 08 and 09).
- `@Disabled`/`xit` pending stubs are not a pass: they block `done` and stage 09 unless a
  human-approved exception is recorded.

## Standing testability requirements (input to stage 04)

The architect designs to these before the test strategy exists; stage 05 may send an
architecture change request back to stage 04 if one is not met.

1. The Angular HTTP layer is injectable and replaceable by the contract mock service
   (abstract service class + mock) with no backend required.
2. Controllers are thin; business rules live in services that unit tests can reach
   without a Spring context.
3. Persistence and external-system calls sit behind boundaries that integration tests can
   replace or run against containers.
4. Components take data from services/inputs, not from global state, so component tests
   need only the mock service.
5. Time, randomness and identity are injected (clock, current-user provider) so tests are
   deterministic.
6. Each Appian object type has a unit-vs-integration split that the pyramid in stage 05 can
   state without special tooling.
