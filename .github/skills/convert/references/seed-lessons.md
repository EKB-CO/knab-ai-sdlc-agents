# Seed lessons

Adapted from the AI Factory's live runs. Backend lessons target Spring Boot 4 on Java 21 with Jackson 3.

## Frontend (Angular, strict)

- Wrap numbers and other non-strings in `String(...)` inside template literals (`restrict-template-expressions`).
- Do not name an `output()` after a native DOM event (`change`, `submit`, `click`): lint rule `no-output-native`. Use
  `valueChange`, `submitted`, `selected`.
- With `exactOptionalPropertyTypes` an optional property cannot be assigned `undefined`: omit the key or declare the
  type as `T | undefined`.
- Narrow a `Record<string, T> | null` before indexing it (return early or use `?.`) and give the fallback an explicit
  type; `noUncheckedIndexedAccess` makes every index read possibly `undefined`.
- Keep every `data-testid` exactly as in the source; the oracle selects by them.
- Components keep the original element structure, class names and texts when `quality.parity` is `strict`.

## Backend (Spring Boot 4, Java 21)

- Format a Postgres `timestamptz` read with `JdbcClient` like Node's `Date.toJSON()`
  (`yyyy-MM-dd'T'HH:mm:ss.SSS'Z'` in UTC from `OffsetDateTime`/`Instant`), never with `toString()`.
- Read `timestamptz` as `OffsetDateTime` (`rs.getObject(col, OffsetDateTime.class)`), `date` as `LocalDate`,
  `timestamp` as `LocalDateTime`. Never use `Instant` for `timestamptz` reads, and never `java.util.Date` or
  `java.sql.Timestamp` (PMD `ReplaceJavaUtilDate`).
- Run the original SQL with `JdbcClient` and bind request values as `Types.OTHER` (`SqlParameterValue`) so Postgres
  infers types and error messages and status codes stay as in the original.
- Jackson 3: `java.time` support is built in (no `jackson-datatype-jsr310`) and dates are written as ISO strings, but `Instant` drops zero fractions
  (`...:05Z`) while Node's `toJSON()` always writes three digits (`...:05.000Z`). When the contract has the Node
  form, format explicitly with `DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'").withZone(ZoneOffset.UTC)`.
- Jackson 3 answers 400 when a primitive field (`int`, `boolean`) is missing or null; Jackson 2 used `0` or `false`. When
  the source accepts it, use the boxed type with `@Nullable` and apply the source's default; when the source has its own
  message, use the boxed type with `@NotNull(message = ...)`.
- Spring Boot 4 is split into modules: a library alone is not configured. Use its starter (`spring-boot-starter-flyway`
  with `org.flywaydb:flyway-database-postgresql`, `spring-boot-starter-restclient`).
- PMD fails the build on a string literal repeated in one file (`AvoidDuplicateLiterals`): declare it once as a
  `private static final String`.
- Never catch a persistence exception inside a `@Transactional` method: the commit then fails and the answer becomes 500.
- Add `@Nullable` on the simple type name (`@Nullable LocalDate` after importing `java.time.LocalDate`).
