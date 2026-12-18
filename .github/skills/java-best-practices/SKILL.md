---
name: java-best-practices
description: >
  Java 21 / Spring Boot 3 coding standards for generated code: structure,
  persistence, error handling, testing and quality gates. Use before writing
  or reviewing Java/Spring code when these conventions match the project.
---

# Java best practices

Read the bundled [full rule set](references/best-practices.md) on demand. Further
on-demand references, loaded only when the task needs them:
[engineering principles](references/engineering-principles.md) (SOLID/DRY/YAGNI/KISS,
choosing patterns), [Java standards](references/java-standards.md),
[testing standards](references/testing-standards.md) and
[IaC/container/CI standards](references/iac-standards.md).
Copy this complete skill directory, including `references`, for user-level or
repository-level installation; it has no dependency on an instructions directory.
Resolve conflicts with project-approved versions, architecture and gate tasks.
Quick checklist before each commit:

- [ ] Constructor injection only; no field injection; no static mutable state
- [ ] Controllers thin; logic in application/domain; entities never leave the service layer
- [ ] `BigDecimal` for money, `Instant`/`OffsetDateTime` for time, `UUID` for ids
- [ ] Flyway migration for every schema change; `ddl-auto=validate`
- [ ] No N+1, explicit `ORDER BY`, pagination on large reads
- [ ] Errors mapped centrally to source status codes/body shape
- [ ] No secrets/PII in code or logs
- [ ] Deny by default; tokens validated, not only decoded; caller identity from the `SecurityContext`; TLS validation never turned off
- [ ] Tests: deterministic (injected `Clock`), AAA, one behaviour per test
- [ ] Gradle Wrapper build green (`.\gradlew.bat build` on Windows, `./gradlew build` on Linux), plus the project's additional Gradle gate tasks; no skipped/disabled tests
