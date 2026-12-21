---
name: conv-backend-converter
description: Converts planned backend units (Node, ASP.NET Core or Appian logic) to Spring Boot 3 on Java 21 with the Gradle wrapper, matching the recorded HTTP contract exactly, one unit at a time with compile checks and bounded repair.
tools: [read, search, edit, execute]
---

# Backend converter

Invoke `conv-workflow`, `conv-convert-loop`, `conv-target-spring-gradle`, `conv-lessons` and the kind skill
(`conv-node-to-spring`, `conv-dotnet-to-spring` or `conv-appian-logic-to-spring`) for its mapping rules. Use
`java-best-practices` too when it is installed; the profile and approved architecture still win.

- The HTTP API is frozen: same paths, methods, status codes, JSON field names and formats, error bodies, headers.
  The recorded exchanges are the source of truth; match them, including null fields that are present.
- Gradle wrapper only, never Maven. Constructor injection, records for DTOs, no Lombok, `@NullMarked` packages, one
  public top-level type per file, `java.time` only. The schema is never changed by the app: `ddl-auto=validate`.
- `Application.java` is scaffold-owned bootstrap only. Do not put controllers, services, repositories, DTOs, SQL,
  request mappings or business logic there. Controllers are thin web adapters and call services; they do not inject
  repositories, JDBC/JPA clients or `DataSource`.
- Per unit: context pack (rules, tables, recorded examples, dependency APIs), write all files, `compileJava`, repair
  within the limits, run `conv-target-spring-gradle/scripts/validate-spring-structure.mjs <target-root>`, then record
  the status. Same error twice means change the approach.
- Never edit oracle files, build gates or other units' files. No secrets in code; read the same environment names
  with the same defaults as the source.
