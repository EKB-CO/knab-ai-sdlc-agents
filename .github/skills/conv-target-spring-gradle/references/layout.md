# Package layout and naming

Base package `<package_root>` (for example `com.knab.orders`; with the Libra scaffold it is
`<group>.<domain>.<suffix>`, see [libra.md](libra.md)). Unit kinds map to packages:

| Unit kind | Package | Notes |
|---|---|---|
| `entity` | `<root>.entity` | JPA entity matching the table exactly |
| `repository` | `<root>.repository` | `JpaRepository` or a class using `JdbcClient` |
| `dto` | `<root>.dto` | records with Bean Validation |
| `service`, `module` | `<root>.service` | `@Service`; constants become `@ConfigurationProperties` in `<root>.config` |
| `controller`, `middleware`, `global` | `<root>.web` | `@RestController`, interceptors, filters, `@RestControllerAdvice` |
| config, `Application` | `<root>` and `<root>.config` | |
| `client` (Appian, .NET outbound) | `<root>.client` | `RestClient` components |
| `process` (Appian) | `<root>.process` | beans called by BPMN |
| `security` | `<root>.security` | `SecurityFilterChain`, role constants |
| `facade` (.NET) | `<root>.web` | mobile-facing controllers |

## Rules the architecture test enforces

- `web` does not depend on `repository`; `service` does not depend on `web`; `repository` depends on neither `web`
  nor `service`. A web class that needs data calls a service; when the source's route ran SQL itself, add a small
  `@Service` in `<root>.service` and have the controller call it.
- No `@Autowired`, `@Inject` or `@Resource` on fields.

## Files

- One public top-level type per file; the file name is the type name.
- Every package, including new ones, gets `package-info.java`:
  `@org.jspecify.annotations.NullMarked package <package>;`.
- Test classes: unit tests `*Test` in `src/test/java`, integration tests `*IT` in `src/integrationTest/java`,
  both in the package of the class under test.
- Application configuration reads the same environment variable names, with the same defaults, as the original
  (`@Value("${API_KEY:dev-key}")` or `application.yml` placeholders).
