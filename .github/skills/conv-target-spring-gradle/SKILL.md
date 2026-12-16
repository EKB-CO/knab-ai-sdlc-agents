---
name: conv-target-spring-gradle
description: Scaffold and conventions of the Spring Boot 3 target on Java 21 with the Gradle wrapper (Error Prone and NullAway, Spotless, Checkstyle, SpotBugs, PMD, ArchUnit, JaCoCo, Testcontainers, separate integration tests) used by Node, .NET and Appian logic conversions. Use for the scaffold stage of backend slices and whenever the Java target conventions are needed.
---

# Spring Boot target (Java 21, Gradle)

Used by `node-spring`, `dotnet-spring` and `appian-spring` slices. Java builds use the committed Gradle Wrapper,
never Maven. Compatible with the Knab `java-best-practices` skill (use it too when installed); the profile and the
approved architecture win. This skill is the same quality bar as the AI Factory's Spring template, ported to
Gradle and Spring Boot 3.

## Scaffold (stage `scaffold`, owner `conv-lead`)

1. Resolve and record in `run.json` `versions`: latest stable Spring Boot **3.x**, Gradle (the newest release that
   supports it), and the latest stable of every `__PLACEHOLDER__` plugin and library in
   [assets/build.gradle.kts](assets/build.gradle.kts). Do not copy versions from anywhere else; look them up.
2. Target path from the profile (`services/{app}-java`). Group id and base package from the profile `package_root`
   (ask if null). Artifact id from the app name.
3. Copy [assets/](assets/) into the target, replacing `__PACKAGE__`, `__PACKAGE_PATH__`, `__GROUP_ID__`,
   `__ARTIFACT_ID__`, `__SOURCE__` and every version placeholder; `gitignore` becomes `.gitignore`,
   `__COVERAGE_MIN__` is `gates.coverage.min` from the profile. Add pinned packages from `decisions.md` at the
   `// conv:dependencies` marker.
4. Generate the wrapper: `gradle wrapper --gradle-version <resolved>` (Gradle is installed in the kit's container
   image for exactly this). Without Gradle, copy `gradlew`, `gradlew.bat` and `gradle/wrapper/` from an existing
   Knab project. Commit nothing; the wrapper files belong in the target.
5. Copy the source database's schema and seed SQL to `src/test/resources/schema/` (numbered files, loaded in order) so
   tests also run on a Testcontainer outside the oracle environment.
6. Prove the empty project: `./gradlew clean check`. It must pass with every gate wired (compile with `-Werror`, Error
   Prone and NullAway, Spotless, Checkstyle, SpotBugs, PMD, ArchUnit, unit and integration tests, JaCoCo verification).
   `scaffold` is `passed` only when it does; record the versions and the result.

## Conventions

- Package layout and one-type-per-file rules: [references/layout.md](references/layout.md). Every package has a
  `package-info.java` with `@NullMarked`.
- Constructor injection, records for DTOs, no Lombok, no field injection, `java.time` only, one public top-level type per
  file. `ddl-auto: validate` with the existing schema; the application never changes the schema. Appian logic and .NET
  slices that create a new schema use Flyway migrations and still validate.
- Jackson 2 (`com.fasterxml.jackson`) with Spring Boot 3. Spring Data JPA, `JdbcClient` for SQL that does not fit JPA.
- Integration tests extend `IntegrationTest` (MockMvc, real PostgreSQL). When `TEST_JDBC_URL` is set (container with
  scratch services) it is used instead of a Testcontainer.
- Quality gates and how to run them: `conv-quality-tests` `references/quality-gates.md`. Baseline rationale:
  [references/gradle-baseline.md](references/gradle-baseline.md).

## Rules

Never lower a compiler, Error Prone, NullAway or coverage setting. If a chosen plugin version lacks a check, remove
that one check, record why in `run.json`, and tell the user. The only coverage exclusion is the `Application` entry
class, reported as an exemption.
