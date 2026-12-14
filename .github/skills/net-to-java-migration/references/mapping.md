# .NET to Java mapping

Starting point only: confirm against the approved architecture, ADRs and consumer constraints. Prefer what the chosen framework already provides. Defaults assume Spring Boot. Read [pitfalls](pitfalls.md) before porting logic.

## Frameworks and platform
| .NET | Java default | Notes |
|---|---|---|
| ASP.NET Core MVC / Web API / minimal APIs | Spring Web MVC | Keep routes, status codes and payloads identical |
| Middleware pipeline | Servlet filters, `HandlerInterceptor`, `@ControllerAdvice` | Order matters; replicate it |
| Model binding and validation (DataAnnotations, FluentValidation) | Bean Validation (Jakarta Validation), custom validators | Keep message text and error shape |
| Dependency injection (`IServiceCollection`) | Spring DI, constructor injection | Match lifetimes: singleton, scoped (request), transient (prototype) |
| `IOptions<T>`, appsettings.json | `@ConfigurationProperties`, application.yml, profiles | Environment variable naming differs |
| `ILogger<T>` | SLF4J with Logback | |
| Hosted services, `BackgroundService` | `@Scheduled`, `SmartLifecycle`, executors | |
| Hangfire, Quartz.NET | Quartz, Spring Scheduling, JobRunr | Preserve schedules and retry semantics |
| SignalR | Spring WebSocket/STOMP | Different protocol; check clients |
| gRPC | grpc-java / Spring gRPC | |
| WCF / SOAP | JAX-WS (Jakarta XML Web Services), Spring WS | No direct hosting equivalent; flag as risk |
| Razor / MVC views | Thymeleaf | Rewrite templates; note the behavioural differences |
| Blazor, WinForms, WPF, Web Forms | no equivalent | Escalate: separate decision needed |
| Windows services, registry, COM | no equivalent | Escalate |
| Health checks | Spring Boot Actuator | |
| Swagger / Swashbuckle | springdoc-openapi | |
| Identity, JWT bearer, cookies | Spring Security | Map each policy and claim exactly |

## Data
| .NET | Java default | Notes |
|---|---|---|
| EF Core | Spring Data JPA (Hibernate) | See pitfalls on tracking, lazy loading, transactions |
| Dapper, ADO.NET | Spring `JdbcClient` / `JdbcTemplate`, jOOQ | Keep SQL identical where possible |
| EF migrations | Flyway (default) or Liquibase | Reuse the existing schema when the database is shared |
| `DbContext` unit of work | `@Transactional` service methods | |
| Stored procedures | `SimpleJdbcCall` / `CALL` | Keep logic in the database unless a decision says otherwise |
| Redis (`StackExchange.Redis`) | Spring Data Redis, Lettuce | |
| Entity Framework `IQueryable` | Derived queries, `@Query`, Specifications, Querydsl/jOOQ | Be careful with where translation happens |

## Libraries
| .NET | Java |
|---|---|
| Newtonsoft.Json, System.Text.Json | Jackson |
| AutoMapper, Mapster | MapStruct, or hand-written mappers (prefer simple code) |
| MediatR | plain service calls; keep only if the source behaviour needs the pipeline |
| Polly | Resilience4j |
| Serilog, NLog | SLF4J + Logback |
| HttpClient / Refit | Spring `RestClient`/`WebClient`, OpenFeign |
| MailKit, SmtpClient | Jakarta Mail, Spring Mail |
| Azure SDK / AWS SDK for .NET | Matching Java SDK |
| CsvHelper, EPPlus, ClosedXML | Apache Commons CSV/OpenCSV, Apache POI |
| Humanizer, NodaTime | `java.time` and small helpers |
| Moq, NSubstitute | Mockito |
| xUnit, NUnit, MSTest | JUnit 5 |
| FluentAssertions | AssertJ |
| Bogus, AutoFixture | Instancio, Datafaker, or builders |
| Testcontainers for .NET | Testcontainers for Java |
| WebApplicationFactory | `@SpringBootTest` with `MockMvc` / `TestRestTemplate` / `WebTestClient` |

## C# language constructs
| C# | Java |
|---|---|
| class / struct / record / record struct | class / record (no value-type struct; see pitfalls) |
| property `{ get; set; }` | accessor methods; records for immutable data |
| `init` | constructor or record component |
| `interface` default methods | `interface` default methods |
| extension methods | static utility methods or instance methods on the type |
| partial classes | single class (merge) |
| `using` / `IDisposable` | try-with-resources / `AutoCloseable` |
| events and delegates | listener interfaces, `Consumer`/`Function`/`Supplier` |
| `async`/`await`, `Task<T>` | `CompletableFuture<T>`, virtual threads, or plain blocking code (decide in an ADR) |
| `Nullable<T>`, `int?` | boxed type, `Optional<T>` for returns |
| `string?` nullable reference types | annotations (`@Nullable`) optional |
| pattern matching / switch expressions | pattern matching for `instanceof` and `switch` (Java 21) |
| generics (reified) | generics (type-erased) |
| `enum` with `[Flags]` | `EnumSet` or bit mask |
| `Dictionary`, `List`, `HashSet` | `Map`/`HashMap`, `List`/`ArrayList`, `Set`/`HashSet` |
| LINQ | Streams, or plain loops when clearer |
| `Span<T>`, `unsafe`, P/Invoke | no direct equivalent; flag as risk |
| attributes | annotations |
| `Guid` | `UUID` |
| `DateTime`, `DateTimeOffset`, `TimeSpan` | `LocalDateTime`/`Instant`/`ZonedDateTime`/`OffsetDateTime`, `Duration`/`Period` |
| `decimal` | `BigDecimal` |

