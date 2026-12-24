# Target Architecture & Tech Stack (architecture-design.md)

Audience: AI agents (and humans) that migrate source applications — typically .NET, possibly hosted on AWS / using MongoDB or other stores — to the **target platform** below.

This document is **normative**. The source system's cloud, database and framework are *inputs to translate*, never to copy. If a source construct has no clear equivalent here, do not improvise: raise a question (see §9).

## 1. Target platform (fixed)

| Concern | Target |
|---|---|
| Cloud | **Microsoft Azure** |
| Database | **PostgreSQL 16** (Azure Database for PostgreSQL – Flexible Server) |
| Language / runtime | Java 21 LTS (virtual threads allowed) |
| Framework | Spring Boot 3.x (Spring Web MVC, Validation, Security, Actuator) |
| Build | Gradle (Gradle Wrapper committed), single or multi-project |
| Persistence | Spring Data JPA / Hibernate; Flyway for schema migrations; `JdbcTemplate`/jOOQ allowed for hot paths and reports |
| Hosting | Azure Container Apps (container image from Azure Container Registry) |
| Secrets / config | Azure Key Vault + managed identity; Spring `@ConfigurationProperties`; no secrets in code or images |
| Messaging | Azure Service Bus (queues/topics) |
| Object storage | Azure Blob Storage |
| Identity | Microsoft Entra ID (OAuth2/OIDC, Spring Security resource server) |
| Observability | OpenTelemetry → Azure Monitor / Application Insights; structured JSON logs; Actuator health probes |
| CI/CD | GitHub Actions: build, test, container build, push to ACR |
| Local dev | `docker compose` with PostgreSQL (+ Azurite / Service Bus emulator where needed) |

## 2. Non-negotiable principle: behavioural parity

The Java application must behave like the source application:

- **Same external contract**: routes, HTTP verbs, headers, query/body parameters, status codes, JSON field names, casing, null/absent handling, enum representations, date/time formats, validation messages, pagination and sorting defaults, error payload shape.
- **Same business logic**: rules, calculations, rounding (`BigDecimal` with the source's scale and `RoundingMode`), ordering, idempotency, concurrency semantics, side effects.
- **Same final state in the data store**: for an identical request sequence, the resulting data (after mapping to the PostgreSQL model) must be equivalent — values, relationships, counts, soft-delete flags, audit fields.
- Intentional deviations are allowed only when explicitly approved (an answered question) and are recorded in `MIGRATION_REPORT.md`.

## 3. Code architecture

Hexagonal / layered, package-by-feature:

```
com.<org>.<app>.<feature>
  api/            controllers, request/response DTOs (records), exception handlers
  application/    use cases / services, transaction boundaries, ports (interfaces)
  domain/         entities, value objects, domain services, domain exceptions (no Spring/JPA types where practical)
  infrastructure/ JPA repositories, adapters (Service Bus, Blob, HTTP clients), config
```

Rules:
- DTOs ≠ entities. Never expose JPA entities over HTTP.
- Constructor injection only. No field injection, no static state.
- One `@ControllerAdvice` maps domain/validation errors to the **source's** status codes and error body shape (not necessarily RFC 7807 — use problem+json only if the source did).
- Transactions on the application layer (`@Transactional`), read-only where applicable.
- Configuration via typed `@ConfigurationProperties`; profiles `local`, `test`, `azure`.
- Background jobs/timers → Spring `@Scheduled` or Service Bus consumers; keep schedules and retry semantics identical to the source.

## 4. .NET → Java construct mapping

| .NET | Java |
|---|---|
| ASP.NET Core controllers / minimal APIs | Spring `@RestController` |
| Model binding / DataAnnotations / FluentValidation | Bean Validation (Jakarta) + custom validators; keep messages |
| Middleware / filters | `OncePerRequestFilter`, `HandlerInterceptor`, `@ControllerAdvice` |
| DI container / `IOptions<T>` | Spring DI / `@ConfigurationProperties` |
| Entity Framework Core | Spring Data JPA (+ Flyway); explicit fetch plans, no lazy surprises |
| LINQ | Streams, Spring Data derived queries, `Specification`, JPQL/SQL |
| `async`/`Task` | Synchronous code on virtual threads; `CompletableFuture` only when concurrency is semantically required |
| `decimal` | `BigDecimal` (never `double`) |
| `DateTime` / `DateTimeOffset` | `Instant` / `OffsetDateTime`; persist `timestamptz`; keep the source's UTC/local semantics |
| `Guid` | `UUID` |
| `string` enums / int enums | Java `enum` with explicit serialization mapping matching the source JSON |
| `System.Text.Json` / Newtonsoft | Jackson, configured to reproduce source naming/null/date behaviour |
| `HttpClient` / Polly | Spring `RestClient`/WebClient + Resilience4j with equivalent timeouts/retries |
| `ILogger` | SLF4J (structured, no PII) |
| xUnit / NUnit, Moq, FluentAssertions | JUnit 5, Mockito, AssertJ |
| `IHostedService` / `BackgroundService` | `@Scheduled` / `SmartLifecycle` / listener containers |

## 5. Cloud service mapping (source → Azure)

| Source (examples) | Azure target |
|---|---|
| AWS ECS/EKS/Fargate/Lambda/Beanstalk | Azure Container Apps (AKS only if justified by a question) |
| AWS S3 | Azure Blob Storage |
| AWS SQS / SNS / EventBridge | Azure Service Bus (queues / topics / subscriptions) |
| AWS Secrets Manager / SSM Parameter Store | Azure Key Vault / App Configuration |
| AWS Cognito / IdentityServer / custom JWT | Microsoft Entra ID (OIDC) — token claims mapped, document the mapping |
| AWS CloudWatch / X-Ray | Azure Monitor / Application Insights via OpenTelemetry |
| AWS RDS / Aurora / SQL Server / DynamoDB / MongoDB / DocumentDB | **PostgreSQL** (see §6) |
| AWS ElastiCache (Redis) | Azure Cache for Redis |
| AWS API Gateway | Azure API Management **or** the app itself — ask if the gateway holds logic (auth, throttling, transforms) |
| IAM roles | Managed identity + Azure RBAC |

## 6. Data mapping to PostgreSQL

General: Flyway versioned migrations (`V1__…`), snake_case identifiers, explicit constraints (PK/FK/unique/check/not null), indexes mirroring source query patterns, `timestamptz` for instants, `numeric(p,s)` for money.

**MongoDB / DocumentDB / DynamoDB (document stores)**
- Stable, repeatedly-queried structure → relational tables with FKs.
- Embedded arrays of value objects → child table (preserve array order with a `position` column when order matters).
- Genuinely schemaless / sparse fields → `jsonb` column (with GIN index only if queried).
- `ObjectId` → keep the original as `legacy_id text unique` **and** use `uuid`/`bigint` PK; preserve any externally visible id format if the API exposes it.
- Reproduce uniqueness/ordering/default-sort behaviour that Mongo gave implicitly (natural order is not guaranteed — order explicitly and ask if the source relied on it).
- Multi-document transactions/atomic operators (`$inc`, `findAndModify`) → single SQL transaction / atomic `UPDATE … SET x = x + ?` / optimistic locking.

**SQL Server / MySQL / other relational sources**
- Translate types and collations deliberately (`nvarchar`→`text`/`varchar(n)`, `datetime2`→`timestamptz`, `bit`→`boolean`, `uniqueidentifier`→`uuid`, identity→`generated always as identity`); case-insensitive comparisons → `citext`/`lower()` indexes where the source relied on CI collation.
- Stored procedures/triggers: port logic into the application layer unless a question decides otherwise; behaviour must be identical.

**Data migration** (when the task includes moving existing data): idempotent, re-runnable scripts/tools with row-count and checksum reconciliation report.

## 7. Security baseline

- OAuth2/OIDC with Entra ID; method/route-level authorization equivalent to the source (roles/claims/policies mapped one-to-one).
- Validate all input; parameterised queries only; no secrets in repo, logs or images; dependency scanning enabled in CI.
- CORS, rate limiting, headers: replicate source behaviour.

## 8. Testing baseline

- JUnit 5 + AssertJ + Mockito for units.
- **Contract tests** (MockMvc or REST Assured) encoding each source endpoint's observed behaviour (golden request/response pairs derived from source code, tests, docs, fixtures).
- **Integration tests** with Testcontainers PostgreSQL + Flyway; assert final DB state for scenario sequences ("same requests ⇒ same state").
- WireMock for external HTTP; Testcontainers/emulators for Service Bus/Blob when feasible.
- ArchUnit for layering rules; JaCoCo coverage gate (≥ 80% line on application/domain).
- Gradle Wrapper build must pass before delivery: `.\gradlew.bat build` on Windows or `./gradlew build` on Linux, plus the project's additional Gradle gate tasks.

## 9. Escalation matrix (when to ask instead of decide)

| Raise to | Typical triggers |
|---|---|
| **BA** | Ambiguous or undocumented business rule; source behaviour looks like a bug (keep it or fix it?); conflicting docs vs code; unclear acceptance of rounding/locale/time-zone behaviour; dead or unreachable code — migrate or drop? |
| **Architect** | No clear Azure/PostgreSQL equivalent; relational vs `jsonb` choice with real trade-offs; API gateway/auth logic outside the app; critical or unlicensed/unsupported dependency; data-volume/performance risk; cross-service transactions; Entra ID claim mapping; anything that would break parity or this document |

Questions are written to the project's approved question artifact using its
configured schema (not supplied by this library). Non-blocking questions proceed
on a stated recommended default (tagged `ASSUMPTION Qn`); blocking ones pause only
the affected component.
