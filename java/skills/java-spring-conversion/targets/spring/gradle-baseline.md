# Gradle baseline and where it differs from the AI Factory

The scaffold satisfies the Knab Gradle baseline (committed wrapper, Java toolchain, `*Test` and `*IT` separated, JaCoCo
verification wired into `check`, Spotless wired into `check`) and adds the factory's static-analysis stack.

| Concern | AI Factory (Maven, Boot 4, Java 25) | This kit (Gradle, Boot 4, Java 21) |
|---|---|---|
| Build | `mvn verify` | `./gradlew check` |
| Formatter | Palantir Java Format | google-java-format through Spotless (Knab baseline); change only with the profile |
| Null safety | Error Prone, NullAway, JSpecify, `@NullMarked` | same, plus `RequireExplicitNullMarking` |
| Static analysis | Checkstyle, SpotBugs with FindSecBugs, PMD (error-prone category) | same through Gradle plugins |
| Architecture | ArchUnit layers and constructor injection | same, in `src/test/java` |
| Project | template | Spring Initializr plus the kit's checks (`scripts/scaffold-spring.mjs`) |
| Web starter | `spring-boot-starter-webmvc` | same |
| JSON | Jackson 3 (`tools.jackson`) | same |
| Testcontainers | 2.x, `org.testcontainers.postgresql` | same, managed by the Boot BOM |
| Coverage gate | warn at 85% | blocking at the profile minimum (Knab default 90%), lines and branches |

## CRAP

Per-method CRAP (complexity squared times (1 minus coverage) cubed, plus complexity) needs unit-test coverage; keep business logic
reachable by unit tests. `<skill>/scripts/coverage-summary.mjs --crap` gives an indication from the JaCoCo XML. The Knab library
requires an approved Gradle-compatible measurement before CRAP becomes a blocking gate (see its `crap-measurement.md`
if installed); until then `gates.crap.mode` stays `warn`.

## When something does not resolve

Plugin or library incompatibilities (for example Error Prone with a very new JDK patch) are real. Fix by choosing a
compatible version in `versions.json` and proving the whole set again with `./gradlew clean check` on JDK 21. Example:
NullAway 0.14.2 and newer stop on a JDK 21 older than 21.0.8. Never fix by removing the check without a recorded reason and the user's agreement.
