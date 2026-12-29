# Spring Boot target (Java 21, Gradle)

Used by `node-spring`, `dotnet-spring` and `appian-spring` slices. Java builds use the committed Gradle Wrapper,
never Maven. Compatible with the Knab `java-best-practices` skill (use it too when installed); the profile and the
recorded decisions win. This file is the same quality bar as the AI Factory's Spring template, ported to
Gradle and Spring Boot 4.

## Scaffold (stage `scaffold`, owner `conv-lead`)

1. Run the script. It asks Spring Initializr (`start.spring.io`) for the project, adds the quality checks of
   [assets/](assets/) and `gradle-parts/`, and writes the target only when everything succeeded:

   ```sh
   node <spring>/scripts/scaffold-spring.mjs <target path> --group <group id> --artifact <artifact id> \
     --package <package root> --source <source path> --profile <path of conversion.profile.yaml>
   ```

   Target path, group and package come from the profile (`output_dir_template`, `package_root`), the artifact id from the
   app name. Spring Boot is the profile's `spring_boot_version`; the versions of the quality tools are the tested set in
   [versions.json](versions.json). Never look up, choose or change a version by hand.
2. Copy the JSON it prints to `versions` in `run.json`.
3. It needs `curl`, `unzip` and access to `start.spring.io`. Without access, download `starter.zip` elsewhere with the
   same values and add `--zip <file>`. When it fails, set `scaffold` `blocked` (`tool-missing`) with its message. Never
   write the build file or the wrapper by hand, and never empty a target folder to make it run.
4. Add the pinned packages of `decisions.md` at the `// conv:dependencies` marker in `build.gradle.kts`.
5. Copy the source database's schema and seed SQL to `src/test/resources/schema/` (numbered files, loaded in order) so
   tests also run on a Testcontainer outside the oracle environment.
6. Prove the empty project: `./gradlew clean check` (JDK 21, Docker or `TEST_JDBC_URL`). It must pass with every gate wired (compile with `-Werror`, Error
   Prone and NullAway, Spotless, Checkstyle, SpotBugs, PMD, ArchUnit, unit and integration tests, JaCoCo verification).
   `scaffold` is `passed` only when it does; record the versions and the result.

## Conventions

- **How the code must look, with examples: [code-style.md](code-style.md).** Read it before writing any class.
- Package layout and one-type-per-file rules: [layout.md](layout.md). Every package has a
  `package-info.java` with `@NullMarked`.
- Constructor injection, records for DTOs, no Lombok, no field injection, `java.time` only, one public top-level type per
  file. `ddl-auto: validate` always. A schema owned by others is never changed. Slices that create a new schema, and
  applications that create their own tables today, use Flyway migrations and still validate.
- Jackson 3 (`tools.jackson`; only its annotations stay in `com.fasterxml.jackson.annotation`). Spring Data JPA, `JdbcClient` for SQL that does not fit JPA.
- Integration tests extend `IntegrationTest` (MockMvc, real PostgreSQL). When `TEST_JDBC_URL` is set (container with
  scratch services) it is used instead of a Testcontainer.
- Quality gates and how to run them: `<skill>/references/quality-gates.md`. Baseline rationale:
  [gradle-baseline.md](gradle-baseline.md).

## Rules

Never lower a compiler, Error Prone, NullAway or coverage setting. A check that a tool version
cannot run is a problem of `versions.json`: report it, do not remove the check. The only coverage exclusion is the `Application` entry
class, reported as an exemption.
