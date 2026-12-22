# Package layout and naming

Base package `<package_root>` (for example `com.knab.orders`). Unit kinds map to packages:

| Unit kind | Package | Notes |
|---|---|---|
| `entity` | `<root>.entity` | JPA entity matching the table exactly |
| `repository` | `<root>.repository` | `JpaRepository`, or a `@Repository` class using `JdbcClient` |
| `dto` | `<root>.dto` | records with Bean Validation |
| `service`, `module` | `<root>.service` | `@Service`; constants become `@ConfigurationProperties` in `<root>.config` |
| `controller`, `middleware`, `global` | `<root>.web` | `@RestController`, interceptors, filters, one `GlobalExceptionHandler` |
| config, `Application` | `<root>` and `<root>.config` | |
| `client` (Appian, .NET outbound) | `<root>.client` | `RestClient` components |
| `process` (Appian) | `<root>.process` | beans called by BPMN |
| `security` | `<root>.security` | `SecurityFilterChain`, role constants |
| `facade` (.NET) | `<root>.web` | mobile-facing controllers |

Run `scripts/validate-spring-structure.mjs <target-root>` before a Spring unit is marked done and again before
quality/review. It rejects monolithic `Application.java` files, implementation classes in the root package, misplaced
Spring stereotypes, multiple top-level types in one file, direct layer violations such as controllers importing
repositories, JDBC, JPA or `DataSource`, and code that breaks [code-style.md](code-style.md).

## Rules the architecture test enforces

- `web` does not depend on `repository` or persistence APIs; `service` does not depend on `web`; `repository`
  depends on neither `web` nor `service`. A web class that needs data calls a service; when the source's route ran SQL
  itself, add a small `@Service` in `<root>.service`, move SQL into `<root>.repository`, and have the controller call
  the service.
- No `@Autowired`, `@Inject` or `@Resource` on fields.

## Files

- One top-level type per file; the file name is the type name.
- `Application.java` contains only the `@SpringBootApplication` bootstrap class and optional `main` method. It never
  contains controllers, services, repositories, request mappings, SQL/JDBC access or DTO/entity types.
- Every package, including new ones, gets `package-info.java`:
  `@org.jspecify.annotations.NullMarked package <package>;`.
- Test classes: unit tests `*Test` in `src/test/java`, integration tests `*IT` in `src/integrationTest/java`,
  both in the package of the class under test.
- Application configuration reads the same environment variable names, with the same defaults, as the original
  (`@Value("${API_KEY:dev-key}")` or `application.yml` placeholders).
