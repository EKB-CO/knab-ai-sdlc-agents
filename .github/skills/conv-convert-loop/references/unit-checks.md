# Unit checks and answer rules

## Angular unit

- Write the whole file. List every component, directive and pipe the template uses in `imports`. Keep exported names
  where they make sense. `inject()` instead of constructor injection. Inline templates with `@if`, `@for`, `@switch`.
- Check 1, typecheck just the unit: create (once, not committed) `tsconfig.unit-check.json` in the target app that
  extends `tsconfig.app.json` and lists only the unit file and the converted files it imports, then
  `npx ngc -p tsconfig.unit-check.json --noEmit`. It takes seconds and runs with strict templates. Full
  `npm run typecheck` runs at verify.
- Check 2: `npx eslint <file> --max-warnings 0`. Run `npx eslint --fix <file>` and `npx prettier --write <file>` first;
  repair by hand only what is left.
- Typical recurring errors are in `conv-lessons`: `String(...)` in template literals, no outputs named after native
  DOM events, `exactOptionalPropertyTypes`, narrow `Record | null` before indexing.

## Spring unit

- Write every file the unit needs. Main code only under `src/main/java`, tests under `src/test/java`. One public
  top-level type per file, base package from the profile, constructor injection, records for DTOs, no Lombok, no field
  injection. Mark packages `@NullMarked` and use `@Nullable` on simple names (import the type, then write
  `@Nullable LocalDate`).
- Answer shape for yourself: a one-line approach, then each file with its path. Reject your own file if the path
  contains `..`, is not under `src/main/java` or `src/test/java`, or is not a `.java` file.
- Check 1: `./gradlew compileJava -q` (all main sources, with Error Prone and NullAway). Compile errors go back into
  the loop with the exact diagnostics. When the errors sit in a caller file the unit may not change, say so.
- Check 2: `./gradlew spotlessApply` then `./gradlew spotlessCheck checkstyleMain -q` for the unit's files.
  Full `./gradlew check` runs in the quality stage.
- Check 3: run the target Spring structure gate from the library:
  `node <conv-target-spring-gradle>/scripts/validate-spring-structure.mjs <target-root>`. Do not mark the unit done if
  it reports a monolithic `Application.java`, root-package implementation class, misplaced Spring stereotype or
  multiple top-level types in one file. A controller that imports repositories, JDBC, JPA or `DataSource` is also a
  failed unit; split the missing service/repository units instead of adding logic to the controller.
- Timestamp rule: never bind or read a Postgres `timestamptz` as `Instant` (the driver does not convert it); use
  `OffsetDateTime`. Never use `java.util.Date`, `java.sql.Date` or `java.sql.Timestamp`; use `java.time` everywhere.
- The converter does not guess behaviour: for a route, replicate the recorded status, headers and JSON exactly.

## Always

- Format with the project's formatter, then run the unit check. Do not mark a unit `done` on a failed check.
- If the check tool is missing, mark the unit `needs_human` with reason `tool-missing`; do not pretend it passed.
