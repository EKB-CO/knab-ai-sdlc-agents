# Mapping rules: ASP.NET Core to Spring Boot 3

Unit kinds: `controller`, `dto`, `service`, `repository`, `client`, `facade`, `middleware`, `security`.
Do not combine kinds in one plan unit. A Minimal API or controller source file that also performs validation,
persistence or business logic still becomes separate DTO/service/repository/controller plan units and target files with
dependencies. The converter must not preserve a source-file-shaped monolith just because ASP.NET kept endpoints,
queries and business rules in `Program.cs` or one controller class.
No conversion unit may target `Application.java`; the scaffold owns the bootstrap class.
`when` uses `kinds` and `features` (`mongodb`, `sql`).

**Target.** Java 21 and Spring Boot 3.2 or newer, Spring MVC (`spring-boot-starter-web`), Bean Validation, Spring Data
(JPA for PostgreSQL, optionally MongoDB during cut-over), `RestClient` for outbound calls. Base package from the profile.
Keep the mobile-facing facade routes byte-identical. The shared Java rules (constructor injection, records,
`@NullMarked`, `java.time`, one type per file, Jackson 2) are those of `conv-node-to-spring` `references/mapping-rules.md`
**general**, **json** and **entity** and of `conv-target-spring-gradle`.

## Rules

- **general** (always). Keep behaviour identical to the .NET service: same routes, status codes, payloads and error
  shapes. Use the recorded HTTP examples as the acceptance test. Write full files under `src/main/java`.
- **controller** (`kinds: controller`). ASP.NET controllers and Minimal API handlers become thin `@RestController`
  methods under the `.web` package with the same HTTP method and path. Model binding and `[FromBody]` / `[FromQuery]`
  become method parameters with `@RequestBody` / `@RequestParam` / `@PathVariable`. Controllers call services only;
  they do not inject repositories, JDBC/JPA clients or run SQL. Move persistence and business logic into
  repository/service units.
- **dto** (`kinds: dto`). C# records and DTO classes become Java records or simple classes with Bean Validation
  annotations matching DataAnnotations and FluentValidation rules. JSON property names as in the contract
  (`[JsonPropertyName]`, camelCase default of System.Text.Json).
- **service** (`kinds: service`). Injected services become `@Service` beans with constructor injection. Keep the public
  method names the unit tests and controllers expect. `async`/`await` becomes plain blocking calls unless a decision
  says otherwise.
- **repository-mongo** (`kinds: repository`; `features: mongodb`). MongoDB repositories and collections become Spring
  Data MongoDB during cut-over, or JPA repositories on the migrated PostgreSQL tables when the shared schema is ready.
  Document field names that other applications still read must stay compatible
  ([mongo-to-postgres](mongo-to-postgres.md)).
- **repository-sql** (`kinds: repository`; `features: sql`). EF Core or Dapper access becomes Spring Data JPA or
  `JdbcClient` against the same tables.
- **http-client** (`kinds: client`). `HttpClient` and Refit clients become Spring `RestClient`. Calls tagged as Appian web
  APIs use the endpoint map of the approved `appian-spring` slice (new base URL, same path when possible); the base URL
  is a property, never a literal.
- **facade** (`kinds: facade`). The mobile BFF surface keeps every path, payload field and status code. Only the
  downstream base URL changes from Appian to the converted Java APIs.
- **security** (`kinds: middleware, security`). ASP.NET authentication filters become Spring Security filters or
  resource-server JWT validation. Preserve which routes are anonymous.
