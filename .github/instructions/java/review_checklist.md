# Java review checklist (apply to every changed file)

Severity guide: 🚨 BLOCKING = bug / security / data loss / requirement not met / red CI · ⚠️ IMPORTANT = real maintainability or correctness debt · 💡 SUGGESTION · 🪶 NIT.

## 1. Ticket requirements and parity
- Each acceptance criterion of the ticket maps to code **and** a test; unmapped ones are 🚨.
- External contract unchanged vs. source: routes, verbs, status codes, JSON names/casing, null handling, enum and date/time formats, validation messages, pagination/sorting defaults, error payload shape.
- Business rules, rounding (`BigDecimal` scale + `RoundingMode`), ordering, idempotency and side effects match the source.
- Scope creep: changes unrelated to the ticket are ⚠️ (ask to split).

## 2. Correctness and Java quality
- Null-safety: `Optional` used for return values only, no `Optional.get()` without check, no NPE-prone chains.
- Resource handling: try-with-resources; no leaked streams/connections/executors.
- Concurrency: no shared mutable state in singletons/beans; correct `@Transactional` boundaries (no self-invocation, no long transactions around remote calls); virtual-thread-safe code (no `synchronized` pinning around blocking IO).
- Exceptions: no swallowed exceptions, no `catch (Exception)` without rethrow/log, domain exceptions mapped to HTTP errors in one `@ControllerAdvice`.
- Equality/hash, immutability (records for DTOs/value objects), correct `equals/hashCode` on JPA entities.
- Streams/collections: no side effects in streams, no accidental O(n²), explicit `Comparator`s.

## 3. Spring Boot / architecture
- Package-by-feature, hexagonal layering per [architecture-design.md](architecture-design.md); controllers thin, logic in services, no entity leakage into API DTOs.
- Constructor injection only; no field `@Autowired`; configuration via `@ConfigurationProperties`.
- Bean Validation on request DTOs (`@Valid`), consistent error payloads.
- No new dependency without justification; versions managed by the Spring BOM.

## 4. Persistence (PostgreSQL 16, JPA, Flyway)
- Every schema change is a **new, forward-only Flyway migration**; applied migrations are never edited.
- N+1 queries (`@OneToMany`/`@ManyToOne` lazy access in loops), missing indexes for new query predicates/FKs, unbounded `findAll()` on large tables, missing pagination.
- Correct types: `timestamptz`, `numeric(p,s)` for money, `uuid`; no `float/double` for money.
- Optimistic/pessimistic locking where the source relied on concurrency control.
- Data-state parity: tests prove the same final data for the same request sequence (Testcontainers PostgreSQL preferred over H2).

## 5. Security
- No secrets, tokens, connection strings in code, config, logs or tests (Azure Key Vault / env only).
- Input validation, parameterised queries only (no string-concatenated SQL/JPQL), safe deserialisation, no sensitive data in logs or error messages.
- Spring Security: endpoints authenticated/authorised as in the source (Entra ID OIDC resource server); tokens validated, not only decoded; CSRF/CORS as recorded in the architecture. Details: `java-best-practices` reference `best-practices.md`, section "Authentication and authorization".
- Dependency and Dockerfile sanity (non-root user, pinned base image) when touched.

## 6. Tests and build
- New/changed behaviour has meaningful assertions (not only "no exception"); edge/negative cases covered; no `Thread.sleep` flakiness.
- Gradle Wrapper build (`.\gradlew.bat build` on Windows, `./gradlew build` on Linux) and the project's additional Gradle gate tasks are green; any CI failure in `ci_failures.md` is 🚨 BLOCKING.
- **Quality gates (CI-enforced, both 🚨 BLOCKING when red):** max method **CRAP ≤ 12** (crap4java job) and unit test **line coverage ≥ 93%** (JaCoCo check on the domain/application packages). Take the numbers from `ci_failures.md` / the CI logs; do not guess them. In new or changed code, flag methods that look likely to exceed CRAP 12 (high cyclomatic complexity with thin tests) and changed logic without tests, even when CI is still green.
- Judge tests and design against the `java-best-practices` references `testing-standards.md` and `engineering-principles.md`: no assertion-free tests, no mocking the unit under test, no lowered thresholds/widened coverage exclusions/`-x test`, and no speculative pattern, layer, interface or configurability without a stated requirement (⚠️ IMPORTANT; remove or justify). For migrated code also check suspected source bugs were reproduced and logged as deviations, not silently fixed.
- Test names describe behaviour; no commented-out or `@Disabled` tests without a linked reason.

## 7. Observability and operability
- Structured logging at the right level, no PII; useful context (ids) on errors.
- Actuator health/readiness preserved; configuration externalised; migrations safe for rolling deploys.

## 8. PR hygiene
- PR description follows the template, lists assumptions/open questions, and matches the actual diff.
- Commits are logical; no generated or build output (`build/`, `.gradle/`, `*.log`) committed. The committed Gradle Wrapper is source-managed tooling, not build output.
