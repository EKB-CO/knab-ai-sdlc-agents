# Mapping rules: Appian logic to Spring Boot 3

Unit kinds: `entity`, `module` (constants), `client` (integrations), `service` (expression rules), `process`,
`controller` (web APIs and the task API), `security`. `when` uses `kinds` and `features` (`sail`, `integration`,
`security`, `validation`).

**Libra scaffold.** If `run.json` `versions.scaffold` is `libra`, the target is Java 8 and Spring Boot 2.2 (javax, no
records, contract-first); `conv-target-spring-gradle` `references/libra.md` overrides the Java 21 / Boot 3 text below.

**Target.** Java 21, Spring Boot 3.2 or newer, Spring MVC, Spring Data JPA on a PostgreSQL schema created by Flyway
(`ddl-auto=validate`: never change the schema), Bean Validation, a BPMN engine for process models (decided at the
gate), Jackson 2, Gradle wrapper, base package from the profile. Records for DTOs, constructor injection, no Lombok,
no field injection, one public top-level type per file. Layout: `conv-target-spring-gradle`.

## Rules

- **contract** (`kinds: controller`). The HTTP API of the Appian web APIs is frozen: same paths (kept as given,
  including the `/suite/webapi/` prefix), methods, status codes, JSON field names and value formats, error bodies and
  headers. The recorded examples are the source of truth. Status codes are chosen by the SAIL expression
  (`a!httpResponse(statusCode:)`).
- **general** (always). Keep behaviour identical to the Appian source, including edge cases. Import converted classes only
  from the packages you are given. Write every file you create. An expression rule becomes a public method named like the
  rule in camelCase (`KYC_calculateRisk` becomes `kycCalculateRisk`; a leading all-caps acronym is lower-cased as a
  whole) in the class named by the unit.
- **sail-semantics** (`features: sail`). Lists are 1-based and `x[n]` out of range gives null, not an exception. `null` and
  empty text are different, but `a!isNullOrEmpty` treats empty lists and empty text as null; plain `isnull` is true only
  for null. Arithmetic on null gives null in most functions (`sum` ignores nulls). `a!forEach` iterates in order and
  collects the results of its expression into a list; inside it `fv!item`, `fv!index` (1-based) and
  `fv!isFirst`/`fv!isLast` are the loop values. `if(c, a, b)` evaluates only the chosen branch. `&` concatenates text and
  converts operands with `toString`. Comparison `=` on text is case-insensitive in Appian: use `equalsIgnoreCase`
  unless the source says exact. Numbers: Integer to int or long, Decimal to `BigDecimal` (never double); round with
  `RoundingMode.HALF_UP` like `round`. Dates: Date to `LocalDate`, Date and Time to `Instant` (Appian stores UTC);
  `today()` and `now()` read an injected `java.time.Clock`. `a!localVariables(local!x: v, body)` is a sequence of local
  variables: use Java locals in the same order. `rule!Other(args)` and `#"uuid"(args)` call another rule: call the Java
  method of that rule's class through its injected bean.
- **constants** (`kinds: module`). Constants become one `@ConfigurationProperties(prefix = "app.constants")` class with
  typed fields (Integer to int, Decimal to BigDecimal, Text to String, Boolean to boolean, Date to LocalDate) and the Appian
  value as default. Name each field after the constant in camelCase without the application prefix. Rules read them from
  this bean.
- **entity** (`kinds: entity`). Map the table exactly as introspected (Flyway schema loaded into the scratch database):
  `@Entity @Table`, `@Column` for every column with matching nullability and length, `@Id` plus
  `@GeneratedValue(strategy = GenerationType.IDENTITY)` for identity keys, composite keys via `@IdClass` or
  `@EmbeddedId`. Postgres types: varchar and text to String, integer to Integer, bigint to Long, numeric to BigDecimal,
  boolean to Boolean, date to LocalDate, timestamp to LocalDateTime (stored in UTC), jsonb to String with
  `@JdbcTypeCode(SqlTypes.JSON)`. Also write a `JpaRepository<Entity, Id>`.
- **rules** (`kinds: service`). Expression rules of one Appian folder become one `@Component` class with a public method
  per rule, same parameter order as the rule's inputs, parameter types from the Appian types (see sail-semantics),
  required inputs validated with `Objects.requireNonNull`. A rule that reads record types uses the repository of its
  entity (through a service in `<root>.service` when called from a controller); a rule that calls an integration uses the
  injected client. Each rule test case is a requirement: the method must give the expected result for its inputs.
- **client** (`kinds: client`). A connected system with its integrations becomes one `@Component` using `RestClient`
  built from the base URL property `app.integrations.<system>.base-url` (never a literal). One public method per
  integration, named like the integration in camelCase; path parameters are method arguments; the response is a record of
  the declared fields. API-key authentication: header name from the connected system, value from the property
  `app.integrations.<system>.api-key`. A non-2xx answer throws a runtime exception named after the integration with the
  status in its message.
- **process** (`kinds: process`). The BPMN file is generated by [process-to-bpmn](process-to-bpmn.md); you write the bean it
  calls. One `@Component` named `<processKey>Tasks` with exactly the methods listed: a `public void` method taking the
  engine's `DelegateExecution execution` for every service step (read and write process variables with
  `execution.getVariable/setVariable`, using the variable names given), and a `public boolean` method taking `execution`
  for every condition. The execution type comes from the engine decision (Operaton:
  `org.operaton.bpm.engine.delegate.DelegateExecution`; Flowable: `org.flowable.engine.delegate.DelegateExecution`; Camunda 8:
  job workers). A step that assigns a process variable from a SAIL expression computes the same value in Java. Send-email
  steps use `JavaMailSender`; writes to a data store use the entity repository and are `@Transactional`.
- **controller** (`kinds: controller`). Web APIs become `@RestController` methods with the full path as given
  (`@PostMapping("/suite/webapi/kyc/reviews")`). Inputs: path parameters `@PathVariable`, JSON bodies `@RequestBody` (a
  record per API, field names as the Appian inputs), query parameters `@RequestParam(required = false)`. Status codes
  exactly as the SAIL expression's `a!httpResponse` calls decide; error bodies as recorded. The business logic is the SAIL
  expression's: call the rule beans, do not re-implement them. Controllers never use repositories (the architecture
  test forbids it): an expression that reads records goes into a small `@Service` in `<root>.service` that the controller
  calls. The task API exposes the engine's tasks: list by candidate group, get with variables, claim and complete,
  checking the caller's role.
- **security** (`kinds: security`). Appian groups become roles. `Roles` holds one constant per group
  (`ROLE_<NAME_UPPER_SNAKE>`); `SecurityConfig` is a `SecurityFilterChain` for an OAuth2 resource server (Azure AD JWT): map
  the `groups` claim to roles through a `JwtAuthenticationConverter`, with the group object ids read from the property
  `app.security.group-ids.<role>` (the mapping is a reviewed artifact). Web APIs that Appian protected with an API key
  header and a service account accept either that header (checked by a `OncePerRequestFilter` against
  `app.security.api-key`) or a token with the service account's role. Everything else needs authentication;
  `/actuator/health` is open.
- **json** (always). Jackson 2. Dates as ISO strings: `Date` as `yyyy-MM-dd`, `Date and Time` as ISO-8601 instants in UTC
  with milliseconds. Decimals as JSON numbers. Include null fields that the Appian response includes.
