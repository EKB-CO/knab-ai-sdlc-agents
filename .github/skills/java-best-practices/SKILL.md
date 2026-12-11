---
name: java-best-practices
description: >
  Java 21 / Spring Boot 3 coding standards for generated code: structure,
  persistence, error handling, testing and quality gates. Use before writing
  or reviewing any Java code in this repository.
---

# Java best practices

Read the [full rule set](../../instructions/java/best_practices.md) on demand.
When copying this skill to another project, include that supporting document
under `.github\instructions\java`; preserve its relative path.
Quick checklist before each commit:

- [ ] Constructor injection only; no field injection; no static mutable state
- [ ] Controllers thin; logic in application/domain; entities never leave the service layer
- [ ] `BigDecimal` for money, `Instant`/`OffsetDateTime` for time, `UUID` for ids
- [ ] Flyway migration for every schema change; `ddl-auto=validate`
- [ ] No N+1, explicit `ORDER BY`, pagination on large reads
- [ ] Errors mapped centrally to source status codes/body shape
- [ ] No secrets/PII in code or logs
- [ ] Tests: deterministic (injected `Clock`), AAA, one behaviour per test
- [ ] Gradle Wrapper build green (`.\gradlew.bat build` on Windows, `./gradlew build` on Linux), plus the project's additional Gradle gate tasks; no skipped/disabled tests
