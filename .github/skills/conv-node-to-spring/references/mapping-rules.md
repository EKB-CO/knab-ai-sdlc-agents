# Mapping rules: Node (Express, Fastify, NestJS, routing-controllers) to Spring Boot 3

Unit kinds: `entity`, `dto`, `repository`, `service`, `middleware`, `controller`, `global`, `module`. `when` uses
`kinds`, `features` (`sql`, `validation`, `env`).

**Libra scaffold.** If `run.json` `versions.scaffold` is `libra`, the target is Java 8 and Spring Boot 2.2 (javax, no
records, contract-first); `conv-target-spring-gradle` `references/libra.md` overrides the Java 21 / Boot 3 text below.

**Target.** Java 21 and Spring Boot 3.2 or newer (Spring Framework 6.1+, Jakarta EE 10, Hibernate 6, Jackson 2 in
`com.fasterxml.jackson`), Gradle wrapper, base package from the profile. Spring MVC (`spring-boot-starter-web`),
Spring Data JPA on the **existing** Postgres schema (`ddl-auto=validate`: never change the schema), Bean Validation.
Records for DTOs, constructor injection, no Lombok, no field injection. One public top-level type per file. Package
layout: `conv-target-spring-gradle` `references/layout.md`.

## Rules

- **contract** (always). The HTTP API is frozen: same paths, methods, status codes, JSON field names and value
  formats, error bodies and headers as the original. The recorded examples are the source of truth; match them
  exactly, including field order where shown and `null` fields that are present in the original.
- **general** (always). Keep behaviour identical to the source, including edge cases. Import converted classes only from
  the packages you are given. Write every file you create. Never create placeholder or alternative copies of a class.
  The build fails on compiler warnings and null-safety errors: mark each package `@NullMarked` (`package-info.java`) and
  nullable uses `@Nullable`; put `@Nullable` on the simple name (import `java.time.LocalDate`, then write
  `@Nullable LocalDate`). Checkstyle requires braces on every `if`, `for` and `while` and forbids wildcard and unused imports. PMD
  fails the build on a string literal repeated in one file (`AvoidDuplicateLiterals`): declare such literals (column
  names, JSON keys, messages) once as `private static final String`.
- **entity** (`kinds: entity`). Map the table exactly as introspected: `@Entity @Table(name = "...")`, `@Column(name = ...)`
  for every column with matching nullability and length, `@Id` plus `@GeneratedValue(strategy = GenerationType.IDENTITY)`
  for serial or identity keys, composite keys via `@IdClass` or `@EmbeddedId`, `@ManyToOne(fetch = LAZY)` plus
  `@JoinColumn` for foreign keys only when the services need navigation (otherwise keep the plain id column). Postgres
  types: text and varchar to String, integer to Integer, bigint to Long, numeric to BigDecimal, boolean to Boolean, date to
  LocalDate, timestamptz to OffsetDateTime, jsonb to String with `@JdbcTypeCode(SqlTypes.JSON)`. Columns with database
  defaults: `@Column(insertable = false, updatable = false)` when the app never writes them, or set them in Java exactly
  like the default. Also write a `JpaRepository<Entity, Id>` interface for the table.
- **dto** (`kinds: dto`). Validation schemas (zod, joi, class-validator) become Java records with Bean Validation
  (`@NotNull`, `@NotBlank`, `@Email`, `@Size`, `@Min`, `@Positive`, `@Pattern`); nested objects become nested records
  with `@Valid`; string enums become `@Pattern(regexp = "a|b")` (keeps the string value) unless an enum type is clearly
  better. Optional fields are nullable wrapper types. Keep the JSON property names (`@JsonProperty` when the Java name
  differs).
- **repository** (`kinds: repository`; `features: sql`). Raw SQL and query builders become Spring Data JPA repository
  methods or `@Query`; SQL that does not fit JPA well (ILIKE, RETURNING, bulk updates) uses `JdbcClient` with the same
  SQL. Keep `ORDER BY` and filters exactly. An ORM insert (TypeORM, Prisma, Sequelize) leaves out the columns the
  request did not set so the database default applies: never bind an explicit NULL for them (a NOT NULL column with a
  default would fail); use `DEFAULT` in the VALUES list or leave the column out. Read `timestamptz` columns as
  `OffsetDateTime` (`rs.getObject(col, OffsetDateTime.class)`); the Postgres driver cannot convert them to `Instant`.
  Read `date` columns as `LocalDate` and `timestamp` as `LocalDateTime`. Never use `java.util.Date`, `java.sql.Date` or
  `java.sql.Timestamp` (`rs.getDate`, `rs.getTimestamp`): PMD `ReplaceJavaUtilDate` fails the build. Use `java.time`
  everywhere, also for values bound to a query.
- **service** (`kinds: service, module`). Service modules become `@Service` classes with constructor injection;
  multi-statement writes in a transaction (`BEGIN`/`COMMIT`, `client.query('BEGIN')`) become `@Transactional`. Domain
  errors (custom Error subclasses, thrown NotFound or Conflict) become small RuntimeException classes in the same
  package, handled by the global exception handler.
- **controller** (`kinds: controller`). Routes become `@RestController` methods with the full path from the contract
  (`@GetMapping("/api/products/{id}")`). Path params `@PathVariable`, query params `@RequestParam(required = false)`,
  bodies `@RequestBody`. Explicit statuses via `ResponseEntity` or `@ResponseStatus`. A route that parses ids itself and
  answers 400 for bad ids must take the param as String and do the same. Return DTO records shaped exactly like the
  original JSON (camelCase versus snake_case as recorded).
- **controller-sql** (`kinds: controller`; `features: sql`). Routes that run SQL themselves (no service module in the
  source): put the SQL in a small `@Service` in `<root>.service` using `JdbcClient` with the same SQL, `RETURNING`
  included, so database defaults, row order and database error messages stay as in the original; the controller calls
  that service (a web class must not depend on the repository package). Use `?` or `:name` placeholders, never `$1`.
  The `pg` driver sends parameters untyped and Postgres infers their type, so bind request values (ids from the path,
  dates from the body) as `new SqlParameterValue(java.sql.Types.OTHER, value)`: do not parse or cast them in Java, or
  status codes and database error messages change. Never catch a persistence exception inside a `@Transactional`
  method: the commit then fails and the response becomes 500.
- **validation-errors** (`kinds: controller, global`; `features: validation`). Validation failures must produce the
  original error body and status (see the recorded "empty body" and "invalid" examples): validate manually with
  `Validator` or handle `MethodArgumentNotValidException`, `HandlerMethodValidationException` and
  `HttpMessageNotReadableException` in the global handler, listing fields in the same order.
- **middleware** (`kinds: middleware`). Express or Fastify middleware and Nest guards become a `HandlerInterceptor` (or
  `OncePerRequestFilter` when it must run before routing) registered for the same path prefix in a `WebMvcConfigurer`;
  write the JSON error body exactly like the original (`response.setContentType("application/json")`). Read secrets from
  the same env var with the same default via `@Value("${API_KEY:dev-key}")`.
- **global** (`kinds: global`). App setup becomes configuration: the global error handler becomes a
  `@RestControllerAdvice` producing the same error bodies and statuses; the catch-all 404 handler handles
  `NoResourceFoundException` or `NoHandlerFoundException` with the same body; interceptors registered with the same path
  patterns; CORS like the original (`cors()` means allow all origins). Body size limits through
  `server.tomcat.max-swallow-size` or `spring.servlet.multipart` settings if needed.
- **json** (always). Jackson 2. Dates as ISO strings: `date` columns as `yyyy-MM-dd`, timestamps as ISO-8601 instants in
  UTC with milliseconds like Node's `Date.toJSON()` (`2026-01-02T03:04:05.123Z`): format explicitly with
  `DateTimeFormatter.ofPattern("yyyy-MM-dd'T'HH:mm:ss.SSS'Z'").withZone(ZoneOffset.UTC)`, never `toString()`. A
  `java.sql.Timestamp` read with `JdbcClient` is formatted from `toInstant()`. Boot registers `java.time` support;
  do not add a second `JavaTimeModule`. Include null fields that the original includes.
- **env** (`features: env`). `process.env.X || 'default'` becomes `@Value("${X:default}")` (or `application.yml` with the
  same default).
- **sql-errors** (`features: sql`). Postgres error codes the original checks (for example `err.code === '23505'`) become a
  catch of `DataIntegrityViolationException` (inspect the SQLState when needed) answering the same status and body.
  Where the original answers with the database's message (`err.message`), `pg` gives the bare server message while the
  JDBC driver prefixes `ERROR: ` and appends `Detail:` lines: take
  `NestedExceptionUtils.getMostSpecificCause(ex).getMessage()`, keep only its first line and remove the leading
  `ERROR: `. The JDBC driver is a runtime dependency: do not import `org.postgresql` classes.
