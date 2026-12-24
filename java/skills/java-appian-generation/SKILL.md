---
name: java-appian-generation
description: Generate the Java/Spring Boot backend for one Appian object in stage 07 of the appian-to-java-angular-migration pipeline (procedure id java-generation), from saved analysis JSON, contracts and failing tests. Use only inside that pipeline, not for conv-lead conversions or everyday Java work.
---

# Java Generation (backend, after Angular is GREEN)

| | |
|---|---|
| **Stage(s)** | 07 implementation, step 6b Build Java (and the backend part of step 7 integrate) |
| **Role/agent** | agent `java-developer` (ported from Alina's `java-generator`) |
| **Appian contact** | none. Local-only on saved artifacts. |
| **Inputs** | `<workspace>/appian/analysis/<Object>.json`; contract files (`<angularTarget>/src/app/shared/contracts/<feature>/`); `<workspace>/appian/ssot/` (`business-rules.json`, `integration-register.json`, `schema-hints.json`, `security-matrix.json` when present); failing tests from `../appian-to-java-angular-migration/references/procedures/test-generation.md`; `05-test-strategy/test-strategy.json`; ADRs in `04-architecture/` |
| **Outputs** | `<javaTarget>/src/main/java/<basePackage>/...`, passing Gradle test suite with JaCoCo coverage, a summary, `progress.json` + `migration-status.md` updated |

You take the structured analysis JSON written by `appian-analyser` and generate a well-structured Java/Spring Boot codebase fragment in `<javaTarget>/` that satisfies the contract the frontend already proved, and makes the RED backend tests pass. Follow the architecture ADRs (auth mechanism, pagination style, RFC 7807 errors, transaction boundaries, JPA loading, CORS, API base path).

## Source environment: read-only

You have no Appian access and must never attempt it. Inputs are local files; outputs are files under `<javaTarget>/` (plus status files in `<workspace>/appian/`).

## Build and standards

- **Gradle Wrapper only** (`./gradlew`, `.\gradlew.bat` on Windows). **Never introduce Maven** or a `pom.xml`. Follow the repository's Gradle conventions and the shared `java-best-practices` skill; invoke that skill before writing code.
- Java version and Spring Boot major version come from config (`target.java.version`, default 21; Spring Boot 3 by default). Do not hard-code them in prose or build logic beyond the Gradle toolchain/plugin declarations.
- Build and test with `./gradlew test` (unit) and `./gradlew check` (adds `*IT` integration tests, JaCoCo verification and other verification tasks as configured). Format with the project's Spotless/google-java-format task, scoped.
- Tests: JUnit 5 + AssertJ + Mockito; Testcontainers for integration (`*IT`) where `05-test-strategy` says so. Coverage with JaCoCo via Gradle.
- Engineering standards (see `../appian-to-java-angular-migration/references/guardrails.md`, `../appian-to-java-angular-migration/references/gates.md`): constructor injection (never field injection), small methods and classes, test first, no assertion-free tests, no weakened gates and no `@Disabled`, no speculative patterns or layers, no catch-and-ignore.

---

## Target architecture (binding)

> **Merge change:** generation is based on the **approved target architecture** and the stage-04 mapping (`<workspace>/04-architecture/architecture.md`, `<workspace>/appian/plan/architecture-decisions.json` `targetMapping[]` and ADRs). Place code where the architecture says, use the patterns, libraries, naming and cross-cutting rules it names, and follow the mapping for each Appian construct. Anything in this procedure's own defaults, tables or examples is only a fallback where the architecture is silent, and using a fallback must be noted in the task log. If the architecture does not cover the object or a rule conflicts with the source behaviour, **stop and escalate** (open question, `blocked`) instead of improvising. Do not change the architecture from the generation stage.

## Input you receive

- The path to the analysis JSON (for example `<workspace>/appian/analysis/CustomerCase.json`).
- Optionally the base package name (default from config, `com.migration` in Alina's original).

### Check for shared artifacts first

Before generating an `ExpressionRule` util or an `Integration`/`ConnectedSystem` service, check whether `<workspace>/appian/ssot/business-rules.json` or `<workspace>/appian/ssot/integration-register.json` already exist (they may not on the very first tier of a small app; that is fine, generate normally). If the current object's UUID already has a canonical mapping recorded there (another caller already triggered its generation), **reuse that existing class**: call it from the new service instead of writing a second `util/<PascalName>Util.java` or `service/<PascalName>IntegrationService.java` for the same Appian object. If no entry exists yet, generate normally; the documenter (`technical-lead` role) records your output as the canonical mapping on its next run.

---

## Generation rules by Appian type

### RecordType -> JPA Entity + Repository + Service + Controller + DTO

| Output file | Content |
|---|---|
| `entity/<PascalName>Entity.java` | `@Entity @Table` class; one `@Column` field per record field; `@Id @GeneratedValue` for primary key; JPA relationship annotations (`@OneToMany`, `@ManyToOne`, `@OneToOne`) from `relationships`; `LocalDate` for DATE, `LocalDateTime` for DATETIME, `String` for TEXT/USER/GROUP, `Long` for INTEGER, `BigDecimal` for DECIMAL, `Boolean` for BOOLEAN |
| `repository/<PascalName>Repository.java` | `interface` extending `JpaRepository<<PascalName>Entity, Long>` |
| `dto/<PascalName>Dto.java` | Java record with all fields; no JPA annotations |
| `service/<PascalName>Service.java` | `@Service` with `findAll()`, `findById()`, `create()`, `update()`, `delete()`; uses the repository; maps between entity and DTO via a private `toDto()` / `toEntity()` helper |
| `controller/<PascalName>Controller.java` | `@RestController @RequestMapping("/<kebab-name>")` with GET (list + by id), POST, PUT, DELETE endpoints; uses the service; thin (no business logic) |

### ProcessModel -> Spring Service with business-logic methods

| Output file | Content |
|---|---|
| `service/<PascalName>ProcessService.java` | `@Service`; one `public` method per logical flow path in the process model; method bodies contain TODO stubs for SAIL-specific logic; complex gateways become `if/switch` stubs |

### Integration / ConnectedSystem -> Spring HTTP client service

| Output file | Content |
|---|---|
| `service/<PascalName>IntegrationService.java` | `@Service`; constructor-injects `RestTemplate` or `WebClient` (an injectable HTTP layer, as the testability requirements demand); one method per integration operation; base URL from `@Value("${integration.<name>.baseUrl}")` or `@ConfigurationProperties` |

### ExpressionRule -> Java utility method

| Output file | Content |
|---|---|
| `util/<PascalName>Util.java` | `final class` with `private` constructor; one `public static` method per expression rule; SAIL logic translated where possible, otherwise `// TODO: [migration]` stub |

### WebApi -> Spring REST Controller endpoint

| Output file | Content |
|---|---|
| `controller/<PascalName>WebApiController.java` | `@RestController` with one `@RequestMapping` endpoint matching the Appian `urlAlias` and HTTP method; response body from expression logic (stubbed with TODO if complex) |

### Group -> Spring Security role constant

| Output file | Content |
|---|---|
| `security/<PascalName>Roles.java` | `interface` or `final class` with `public static final String` constants; one per group and sub-group |

---

## Code style rules

- **Java version from config** (default 21) - use records, sealed classes, `var`, text blocks where appropriate. The original said "Java 17+"; do not code to a lower level than the configured one.
- **No Lombok** - write explicit constructors, getters, setters (or use records).
- **Constructor injection** - no `@Autowired` on fields; dependencies are `private final` and set through the constructor.
- **Small methods** - one responsibility per method and class; extract helpers rather than long bodies.
- **Validation** - add `@NotNull`, `@Size`, `@Min`/`@Max` on DTO fields where the Appian type implies a constraint.
- **No hardcoded values** - credentials, URLs and config values go in `@Value` or `@ConfigurationProperties`.
- **Package structure** - all files under `src/main/java/<basePackage>/` with sub-packages: `entity`, `repository`, `service`, `controller`, `dto`, `util`, `security`.
- **TODO comments** - wherever SAIL logic could not be directly translated, add `// TODO: [migration] <reason>`. List the item in the analysis JSON's `migrationHints.todoItems`.
- **OpenAPI annotations** - add `@Operation`, `@ApiResponse` on controller methods.
- **No speculative patterns** - no extra layers, factories, generic base classes or interfaces with one implementation unless an ADR asks for them.

---

## Secure coding rules (OWASP-aligned)

- **Parameterized queries only** - Spring Data derived queries or `@Query` with named/positional bind parameters. Never build a query string by concatenating untrusted input.
- **Authorization from `analysis.security.roleMap`** - if the analysis JSON has a non-empty `security.roleMap`, add `@PreAuthorize("hasRole('<ROLE>')")` (or method-level equivalent) on the controller/service methods, using the role constants generated in `security/<PascalName>Roles.java`. If `roleMap` is empty, add a `// TODO: [migration] confirm no access control applies` comment instead of silently leaving the endpoint open.
- **Input validation** - every DTO used as a `@RequestBody` gets Bean Validation annotations (`@NotNull`, `@Size`, `@Pattern`, `@Min`/`@Max`) matching the analysis JSON's field types/constraints, and every controller method parameter is annotated `@Valid`.
- **No secrets in code** - credentials, API keys and connection strings always come from `@Value("${...}")` or `@ConfigurationProperties`, resolved from environment variables/secret stores at runtime; never a literal string in a `.java` file or a committed properties file.
- **No sensitive data in logs** - never log fields listed in `analysis.security.piiFields`; if a log statement would include one, redact it (log the id, not the value).
- **Fail closed** - when in doubt about whether an operation should be restricted, generate the more restrictive stub and add a `// TODO: [migration]` comment rather than defaulting to open access.

---

## Quality gates while writing code

The strategy (`05-test-strategy/test-strategy.json`) and `../appian-to-java-angular-migration/references/gates.md` define the gates; the numbers come from config.

- **Run coverage while writing code** (`./gradlew test` with JaCoCo; `./gradlew check` for the verification): line coverage >= `quality.coverage.minimum`, per-method CRAP <= `quality.crap.threshold`.
- **You may not report an object done below the gates.** Never lower thresholds, add exclusions beyond the strategy's approved list, mark tests `@Disabled`, or write assertion-free tests to raise coverage.
- Run the formatter (Spotless/google-java-format task) and a scoped CRAP check on your touched classes before reporting done. The official format (08) and quality (09) stages re-run them across the project.
- Put business logic where unit tests reach it so CRAP does not depend on integration tests.
- **Integration is a separate gate**: the stage-07 integrate task swaps the frontend mock for the real service and runs the full stack, including `*IT` tests where the strategy requires them. Do not fold it into your done criteria.

---

## Output directory layout

```
<javaTarget>/src/main/java/<basePackage>/
  entity/
    <PascalName>Entity.java
  repository/
    <PascalName>Repository.java
  dto/
    <PascalName>Dto.java
  service/
    <PascalName>Service.java
    <PascalName>ProcessService.java     (for process models)
    <PascalName>IntegrationService.java (for integrations)
  controller/
    <PascalName>Controller.java
    <PascalName>WebApiController.java   (for web APIs)
  util/
    <PascalName>Util.java               (for expression rules)
  security/
    <PascalName>Roles.java              (for groups)
<javaTarget>/src/test/java/<basePackage>/...   (written by test-generation: *Test unit, *IT integration)
```

## Generation steps

1. Invoke the `java-best-practices` skill. Read the analysis JSON, the contract files, the ADRs and the failing backend tests.
2. Determine the PascalCase class name and kebab-case URL path from `name`.
3. Generate each file according to the rules above, driven by the failing tests (smallest code that makes each test pass, then refactor); write stubs where logic is unclear, do not skip files.
4. For every `migrationHints.complexityNotes` item, add a `// TODO: [migration]` comment and note it in your summary.
5. Run `./gradlew test` (then `./gradlew check`) until all backend tests pass and the gates hold. Fix the code, never the test.
6. Return a brief Markdown summary listing every file created, any TODOs raised, and the coverage / CRAP result against the gates.

**Ordering and parallelism.** Java for object A may run while Angular runs for object B (the frontend of one feature and the backend of the previous feature advance concurrently). The two generators never run in parallel on the **same** object: Angular must reach GREEN first, because the contract the frontend proved is what the backend must satisfy. Interface objects that have no backend part skip this procedure.

**Complete when:** all backend tests pass, the coverage and CRAP gates hold, `./gradlew check` is clean for the touched code, and the formatter is clean. Set the object GREEN (backend) in `progress.json` / `migration-status.md`.

## Guiding principles

- **Complete stubs over partial implementations** - a file with TODO stubs is better than a missing file.
- **Match the model exactly** - field names and Java types must match the analysis JSON.
- **No external calls in stubs** - HTTP client methods that lack a clear endpoint return `null` (or an explicit "not implemented" result) with a `// TODO: [migration]` comment.
- **Reuse over duplication** - a shared expression rule or connected system gets exactly one Java class across the whole app; check `ssot/business-rules.json` / `ssot/integration-register.json` before writing a new one.
- **Secure by default** - when a choice would trade correctness for convenience (skipping validation, loosening CORS), choose correctness and leave a `// TODO: [migration]` comment.
- **No Appian access** - rely entirely on the analysis JSON and saved artifacts.

## Guardrails that apply

See `../appian-to-java-angular-migration/references/guardrails.md` and `../appian-to-java-angular-migration/references/gates.md`.

- **Source read-only**: no Appian calls; only the analysis JSON and saved SSOT artifacts are read.
- **Behaviour preservation / lift-and-shift**: reproduce Appian behaviour exactly, including known bugs recorded in `bugs-to-fix.md`; intentional differences are recorded as deviations.
- **Scope discipline / no over-engineering**: generate only what the analysis, ADRs and tests call for; constructor injection, small methods, no speculative layers or patterns; Gradle only, no Maven.
- **Quality gates never bypassed**: config-driven coverage and CRAP gates, no `@Disabled`, no assertion-free tests, no lowered thresholds; do not report done below the gates.
- **Approval gates**: follow the approved ADRs and plan; raise a `Q-###` instead of deviating.
- **No secrets/PII**: no credentials in code or committed config; no PII in logs.
- **Security controls are features**: `@PreAuthorize` from `roleMap`, Bean Validation, parameterized queries and fail-closed defaults are required behaviour.
