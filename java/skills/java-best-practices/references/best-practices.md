# Java best practices (apply to all generated code)

Apply this reference only where its Java/Spring conventions match the project.
Resolve conflicts with approved project versions, architecture, security policy,
and gate tasks before implementation. Azure and numeric coverage examples below
are not universal requirements.

**Language & style**
- Java 21: use `record` for DTOs/value objects, `sealed` types and pattern matching where they simplify; no preview features.
- Immutability by default; `final` fields; no setters on domain objects unless required by JPA.
- Small, cohesive classes and methods; names express intent; no dead code, no commented-out code.
- `Optional` only as a return type, never as a field/parameter; never return `null` collections.
- Prefer composition over inheritance; interfaces at ports only (no interface-per-class).

**Spring**
- Constructor injection; no `@Autowired` on fields; no service locator.
- `@ConfigurationProperties` + `@Validated` for config; profiles `local`, `test`, `azure`.
- Controllers are thin: map → call use case → map. No business logic, no repositories in controllers.
- `@Transactional` at application services; keep transactions short; avoid I/O to remote systems inside them.
- Never expose entities; map explicitly (records + mappers; MapStruct allowed).

**Persistence**
- Flyway only for schema changes; `ddl-auto=validate`.
- Avoid N+1 (fetch joins/entity graphs/batch size); paginate large reads; explicit `ORDER BY`.
- Use optimistic locking (`@Version`) where the source had concurrency control.
- Parameterised queries only. Index for real query patterns.
- Money `numeric(p,s)` ↔ `BigDecimal`; instants `timestamptz` ↔ `Instant`/`OffsetDateTime`.

**Errors, logging, security**
- Domain exceptions → mapped centrally; do not swallow exceptions; no `catch (Exception)` without rethrow/handling reason.
- SLF4J, parameterised messages, correlation id, no PII/secrets in logs.
- Secrets from Key Vault/env only; never in code, tests, fixtures, or Docker layers.
- Validate at the boundary (Bean Validation) and in the domain for invariants.

**Concurrency & performance**
- Virtual threads for blocking I/O; no shared mutable state; thread-safe by construction.
- Timeouts and bounded retries on every outbound call (Resilience4j), matching source semantics.

**Testing**
- AAA structure, one behaviour per test, descriptive names (`shouldReject_whenQuantityNegative`).
- Deterministic: inject `Clock`/id generators; no sleeps; no test-order dependence.
- Testcontainers for PostgreSQL (reuse containers via singleton), WireMock for HTTP.
- Test pyramid: many unit, focused contract/integration; JaCoCo floor = the project's configured gate (80% only if none is configured; migrated apps use 90% line coverage). See `testing-standards.md`.

**Quality gates**
- Gradle Wrapper build green (`.\gradlew.bat build` on Windows, `./gradlew build` on Linux), plus the project's additional Gradle gate tasks; compile with `-Xlint:all -Werror` where practical; Checkstyle/SpotBugs configured and clean (or documented suppressions with reason).
- Dependencies: latest stable patch of managed versions via Spring Boot BOM; no unmaintained or copyleft-incompatible libraries without a question.
