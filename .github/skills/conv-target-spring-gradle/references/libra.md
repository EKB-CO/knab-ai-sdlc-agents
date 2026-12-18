# Libra archetype scaffold

Source: BAWAG `libra-gradle-archetypes` (`master`), behaviour taken from its specification
[libra-spec.md](libra-spec.md) (kept verbatim next to this file; where the two differ, the specification wins and this
file must be corrected), reviewed at commit `f69a6b004df9a31fd8046d2d54a508f26c760cc7`. The real archetype has not been executed by this kit yet; treat the
first real run as the check of everything marked "confirm" below.

The repository is a **generator**. Its Gradle task `generate` renders a Spring Boot service into
`generated/<name>/`. [scripts/libra-scaffold.mjs](../scripts/libra-scaffold.mjs) drives it; do not hand-run the steps.

## Inputs (profile `target.backend`, asked at intake when null)

| Profile field | Archetype key | Rule |
|---|---|---|
| `libra.domain` | `domain` | lowercase Java package segment, not a keyword |
| `<domain>-<app>` | `name` | lowercase words joined by hyphens; the package suffix is the rest after the first hyphen, hyphens removed |
| `libra.service_type` | `serviceType` | exactly `business` (gateway `gw`) or `core` (`internal`), case-sensitive |
| `libra.include` | `include` | comma list, no spaces. `lucy`, `lucy-database`, `lucy-allegro`, `craftsmen-allegro`, `craftsmen-database`; empty is the base scaffold |
| `libra.group` | `group` | keep `com.bawagpsk.msa`: extension copy destinations hard-code it |
| intake, optional | `version` | initial application version; the script defaults to `1.0-SNAPSHOT` |

`lucy-database` and `lucy-allegro` go together with `lucy`. `craftsmen-*` Java templates sit outside `logic/main`, so the
generator does not copy them: expect configuration and migrations only. The generator does not reject unknown ids; the
script does.

## Exit codes

| Code | Meaning | Next |
|---|---|---|
| 0 | generated, verified, secrets scrubbed, copied to the target | run the build |
| 1 | bad input, non-empty target, or verification failed (missing files, no `@SpringBootApplication`, unresolved `@token@`) | fix and rerun; nothing was copied |
| 2 | blocked: Gradle missing, mirror or plugin resolution failed, `generate` failed | stop, report, record `scaffold` as `blocked`. Never use public endpoints as a fallback |
| 3 | archetype repository not accessible (clone failed or timed out, no git) | announce it, use the template steps in `SKILL.md` |

A GitHub token in `GH_TOKEN` or `GITHUB_TOKEN` is passed to git through its environment config, never in the URL.
Limits: `LIBRA_CLONE_TIMEOUT_MS` (60 s), `LIBRA_GENERATE_TIMEOUT_MS` (15 min). The generator needs an approved Gradle and
JDK pair (`--gradle <bin>` or `GRADLE_BIN`); it has no wrapper of its own.

## After generation

- The script replaces literal Nexus user and password values in `build.config.gradle` with `NEXUS_USER` and
  `NEXUS_PASSWORD` lookups, and a literal `spring.cloud.config.token` with `${CONFIG_SERVER_TOKEN:}`. Its `changed`
  list names file, line and key, never values. Provide the variables from the environment (container: `--env NEXUS_USER
  --env NEXUS_PASSWORD`); never write them to a file. Review other legacy versions and deployment defaults.
- Build in the target on a JDK 8 compatible with the generated Gradle 6 wrapper (container: `JAVA8_HOME`) with the
  wrapper distribution URL pointed at the approved mirror:
  `JAVA_HOME=$JAVA8_HOME ./gradlew --no-daemon build`. Report **scaffold generated** and **application build passed**
  separately. A missing JDK 8 or mirror is `blocked` with the reason, not a pass.
- Record in `run.json`: `versions.scaffold` = `libra`, `versions.libra_commit`, the Java, Spring Boot and Gradle versions
  found in the generated files, and the derived package. Set `package_root` to that package for the units.
- Keep the generated `Jenkinsfile`, `Dockerfile` and `contract/<name>-contract.yaml`.

## Stack when `versions.scaffold` is `libra` (overrides the Java 21 / Boot 3 text elsewhere in the kit)

- Java 8, Spring Boot 2.2.x, Spring 5.2, Hibernate 5, `javax.*` (Bean Validation, persistence, servlet), Groovy Gradle
  (`build.gradle`, `build.config.gradle`). Read the real versions from the generated files; do not upgrade the stack.
- No records, `var`, text blocks, `JdbcClient`, `RestClient`, `HandlerMethodValidationException`, `@NullMarked` or
  `package-info.java` rules. Use immutable classes with constructors, `RestTemplate` or the client the generated
  dependencies provide, `NoHandlerFoundException`, `WebSecurityConfigurerAdapter`. Constructor injection, no field
  injection and `java.time` still apply.
- Controllers are generated from the OpenAPI contract by Swagger codegen during `compileJava`. Change
  `contract/<name>-contract.yaml` and implement the generated interfaces; never edit generated Java under
  `build/generated-sources/`. The frozen HTTP contract from the oracle becomes that file.
- Configuration lives in `bootstrap.yaml`, `application.yaml` and `-local` variants; keep the source's environment names
  where a value is still read from the environment.
- Package root is `com.bawagpsk.msa.<domain>.<suffix>`. The `entity`, `repository`, `dto`, `service`, `web` unit-kind
  split of `layout.md` stays as sub-packages of it.
- Quality gate is the generated build (`./gradlew --no-daemon build`: compile, tests, whatever plugins the archetype
  wires). Error Prone, NullAway, Spotless, Checkstyle, SpotBugs, PMD, ArchUnit, the `integrationTest` source set and
  the JaCoCo gate of the template are **not** present; do not add them without the profile and the user.
  `gates.coverage` applies only when the generated build produces a JaCoCo report; otherwise record the gate as
  `skipped` with that reason.
- Database schema: confirm on the first real run where the `*-database` extension puts its migration (the specification
  gives no path). Converted schema changes go there, as migrations; the application still never changes a schema
  at runtime.
