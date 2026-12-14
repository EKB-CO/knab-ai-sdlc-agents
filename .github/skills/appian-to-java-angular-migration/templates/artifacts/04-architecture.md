# Target architecture (Angular + Java)

## 1. Summary and mode
- Mode: conformance to approved reference | design
- Reference architecture (path/link, version, owner, sign-off):
- Mapping of Appian constructs to target constructs: see section 3a
- Gaps and misfits needing decisions (DD-### / Q-### / ADR):
- Summary:
- Key constraints and what each forces:

## 2. System context
```mermaid
graph LR
  User --> Angular
  Angular --> API[Spring Boot API]
  API --> DB[(Database)]
  API --> ExternalSystem
```

## 3. Components
### C-001: Name
- **Responsibility:**
- **Contract:** REST endpoints / events
- **Realises:** F-001, R-001
- **Appian origin:** objects / site / folder
- **Owns data:**
- **Depends on:**
- **Packages:** Java package and Angular feature folder

### 3a. Mapping (Appian construct -> target construct, location, pattern, reference rule)
| Appian construct | Target construct | Location | Pattern / rule from reference |
|---|---|---|---|

## 4. Technology
| Concern | Appian construct | Target choice | ADR |
|---|---|---|---|
| UI | SAIL interfaces | Angular standalone + Appian Style Library | |
| State | local variables / rule inputs | | |
| API | web APIs / integrations / records | Spring MVC REST | |
| Data | record types / CDTs | Spring Data JPA | |
| Auth | groups / roles | | |
| Process logic | process models | | |
| Testing | Appian tests | JUnit 5, Jasmine/Jest, Playwright | |

## 5. Data design
Entities, ownership, transactions, schema migration approach.

## 6. API and contract rules
Contract-first TypeScript service contract (`shared/contracts/<feature>`), REST shape, error format, pagination.

## 7. Cross-cutting design
Security, validation, error handling, observability, configuration, time and locale.

## 8. Testability requirements honoured
Injectable HTTP layer, thin controllers, service boundaries testable at unit vs integration level.

## 9. Deployment view
See `infrastructure.md`.

## 10. Risks and unsupported Appian capabilities
| Item | Impact | Decision |
|---|---|---|
