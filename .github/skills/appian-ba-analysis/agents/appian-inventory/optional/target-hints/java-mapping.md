# Example target mapping: Java / Angular / PostgreSQL / Azure (OPTIONAL)

Optional appendix. It is **not** part of the inventory agent's core logic and is used only when the target stack is decided and someone asks for target hints (see `README.md` and `pass-8t-target-hints.md`). Hints are written to the overlay file `target-hints.json`, never into `inventory.json`. Mark every entry `hint`. Deviate from the default when the evidence says otherwise and explain why. For another stack, write a sibling file (for example `dotnet-mapping.md`) in the same shape.

## Default mapping

| Appian | Target |
|---|---|
| Interface | Angular component/page (+ reactive form, validators); shared UI pieces to shared Angular components |
| Expression rule (pure logic) | Spring `@Service` method / domain service; reusable utility to util class; decision-heavy to rules table or DMN |
| Expression rule, `subKind: queryOnly` | Spring Data JPA repository method / query (jOOQ or native query for complex aggregations) |
| Decision | DMN (Camunda/Flowable) or a rules table in a service; Architect decides |
| Constant | `application.yml` property / Azure App Configuration / Key Vault (secrets) / enum / DB reference table. A constant changed at runtime (Update/Increment Constant) to DB table or sequence |
| Process model (human workflow) | BPMN engine (Camunda 7/8 or Flowable) **or** Spring state machine + task tables; Architect decides per process. Flag timers, MNI, subprocesses, escalations |
| Process model (straight-through) | Spring service + `@Transactional`; async to Azure Service Bus / Spring events |
| Scheduled process | Spring `@Scheduled` / Quartz / Azure Functions timer / Container Apps job |
| Record type | JPA entity + REST resource + Angular list/detail views; record actions to endpoints + UI actions |
| CDT | JPA `@Entity` (persisted) or DTO/record class (transient) |
| Data store entity / DB table | PostgreSQL table via Flyway/Liquibase; DB-specific source types (MySQL/Oracle/SQL Server) converted to PostgreSQL types (`postgresType`) |
| Integration / connected system | Spring `RestClient`/`WebClient`/OpenFeign + Resilience4j (add retries Appian did not have only if the legacy behavior is preserved or the owner agrees); config in App Configuration/Key Vault |
| Web API | Spring `@RestController` + OpenAPI spec, secured via Entra ID |
| Group / role map | Entra ID group/app role to Spring Security authorities / method security |
| Site / portal | Angular app shell, routing, navigation guarded by role |
| Process report / process analytics | Reporting query/endpoint + Angular grid, or Power BI; process history to audit tables |
| Document / folder | Azure Blob Storage + metadata table |
| Plug-in | Java library, Azure service or custom code; **decide per plugin** |
| Cloud services of another provider | Keep as external (cross-cloud) or replace with an Azure equivalent; **business decision** |
| E-mail / alerts | Azure Communication Services / SMTP via Spring Mail; templates via Thymeleaf |
| Event consumer / Publish Event | Spring Kafka listener / Azure Event Hubs; keep at-least-once semantics and idempotent handlers |

## State machine hints (stateModels)

Java enum + transition service + DB `CHECK` (simple), Spring State Machine (complex guards, no human tasks), or a BPMN engine (human tasks, timers, escalations). Say whether `@Version` optimistic locking is needed. The target reproduces legacy states and transitions, **including the problems found**.

## Security hints

Entra ID app roles/groups + Spring Security; flag anything that does not map 1:1.

## Floating-point money

The decimal input component stores floating point; money needs a precision decision in PostgreSQL.
