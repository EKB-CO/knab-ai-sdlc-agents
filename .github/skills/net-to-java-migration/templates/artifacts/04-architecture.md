# Target architecture

## 1. Summary and mode
- Mode: mirror | custom
- Summary:
- Key constraints and what each forces:

## 2. System context
```mermaid
graph LR
  User --> System
  System --> ExternalSystem
```

## 3. Components
```mermaid
graph TD
  C001[C-001 Web API] --> C002[C-002 Application]
```

### C-001: Name
- **Responsibility:**
- **Contract:** public API, events, or interfaces
- **Realises:** F-001, R-001
- **Owns data:**
- **Depends on:**
- **Package:** `com.example.app.name`
- **.NET origin:** project / namespace

## 4. Technology
| Concern | .NET | Java choice | ADR |
|---|---|---|---|
| Framework | ASP.NET Core | Spring Boot | ADR-002 |
| Data access | EF Core | Spring Data JPA | |
| Validation | DataAnnotations | Bean Validation | |
| Configuration | IOptions | @ConfigurationProperties | |
| Logging | ILogger | SLF4J + Logback | |
| Testing | xUnit | JUnit 5 | |

## 5. Data design
Entities, ownership, transactions, schema migration approach.

## 6. API and integration contracts
| Contract | Consumer | Compatibility rule |
|---|---|---|

## 7. Cross-cutting design
Security, validation, error handling, observability, configuration, time and locale.

## 8. Deployment view
See `infrastructure.md`.

## 9. Risks and unsupported technology
| Item | Impact | Decision |
|---|---|---|
