# Gradle baseline and where it differs from the AI Factory

The scaffold satisfies the Knab Gradle baseline (committed wrapper, Java toolchain, `*Test` and `*IT` separated, JaCoCo
verification wired into `check`, Spotless wired into `check`) and adds the factory's static-analysis stack.

| Concern | AI Factory (Maven, Boot 4, Java 25) | This kit (Gradle, Boot 3, Java 21) |
|---|---|---|
| Build | `mvn verify` | `./gradlew check` |
| Formatter | Palantir Java Format | google-java-format through Spotless (Knab baseline); change only with the profile |
| Null safety | Error Prone, NullAway, JSpecify, `@NullMarked` | same, plus `RequireExplicitNullMarking` |
| Static analysis | Checkstyle, SpotBugs with FindSecBugs, PMD (error-prone category) | same through Gradle plugins |
| Architecture | ArchUnit layers and constructor injection | same, in `src/test/java` |
| Web starter | `spring-boot-starter-webmvc` | `spring-boot-starter-web` |
| JSON | Jackson 3 (`tools.jackson`) | Jackson 2 (`com.fasterxml.jackson`) |
| Testcontainers | 2.x, `org.testcontainers.postgresql` | 1.x managed by the Boot BOM, `org.testcontainers.containers.PostgreSQLContainer` |
| Coverage gate | warn at 85% | blocking at the profile minimum (Knab default 90%), lines and branches |

## CRAP

Per-method CRAP (complexity squared times (1 minus coverage) cubed, plus complexity) needs unit-test coverage; keep business logic
reachable by unit tests. `coverage-summary.mjs --crap` gives an indication from the JaCoCo XML. The Knab library
requires an approved Gradle-compatible measurement before CRAP becomes a blocking gate (see its `crap-measurement.md`
if installed); until then `gates.crap.mode` stays `warn`.

## When something does not resolve

Plugin or library incompatibilities (for example Error Prone with a very new JDK patch) are real. Fix by choosing a
compatible version. Never fix by removing the check without a recorded reason and the user's agreement.
