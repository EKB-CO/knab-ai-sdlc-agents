# Capability catalog: Appian logic to Spring Boot 4

Columns as in `<skill>/sources/react/capabilities.md`. `review: always` records the capability
as a risk in `gates/decisions.md` whatever the scores say. `bpm.engine` and `security.groups` are taken from the profile's
`architecture` block, never chosen here. `package` is a Maven coordinate
without a version (Boot starters are BOM-managed; pin others to a version compatible with the profile's Spring Boot 4 version and Java 21).

| Capability | Option | kind | package | fit | compat | foot | review |
|---|---|---|---|---|---|---|---|
| bpm.engine | Operaton (Camunda 7 fork, embedded): open source, reads BPMN 2.0 | package | `org.operaton.bpm.springboot:operaton-bpm-spring-boot-starter` | 0.85 | 0.8 | 0.5 | always |
| bpm.engine | Flowable (embedded): open source, reads BPMN 2.0, strong user-task and timer support | package | `org.flowable:flowable-spring-boot-starter` | 0.85 | 0.8 | 0.5 | always |
| bpm.engine | Camunda 8 (Zeebe client): reads BPMN 2.0 but needs a separate cluster and a production licence | package | `io.camunda:camunda-spring-boot-starter` | 0.6 | 0.7 | 0.3 | always |
| bpm.engine | Temporal (code-first, Spring Boot 4 support not confirmed: prove it before use): processes become code, not BPMN; needs a second generator and a cluster | package | `io.temporal:temporal-spring-boot-starter` | 0.55 | 0.6 | 0.4 | always |
| bpm.engine | Plain Spring services with a state table: only for a few steps without timers or human tasks | custom | | 0.5 | | 0.9 | always |
| bpm.human-task | Task API on the process engine (claim, complete, deadlines) | custom | | 0.8 | | 0.8 | |
| bpm.timer | Timer events of the process engine | builtin | | 0.9 | | | |
| bpm.timer | `@Scheduled` jobs | builtin | | 0.6 | | | |
| bpm.gateway | BPMN gateways | builtin | | 0.95 | | | |
| bpm.subprocess | BPMN call activity | builtin | | 0.95 | | | |
| bpm.script-task | JavaDelegate beans | builtin | | 0.9 | | | |
| data.persistence | Spring Data JPA on PostgreSQL with Flyway migrations | builtin | | 0.95 | | | |
| data.query | Spring Data JPA repositories and `JdbcClient` | builtin | | 0.95 | | | |
| integration.rest | Spring RestClient (`spring-boot-starter-restclient`) | builtin | | 0.95 | | | |
| integration.rest | OpenFeign | package | `org.springframework.cloud:spring-cloud-starter-openfeign` | 0.6 | 0.7 | 0.5 | |
| integration.soap | Spring Web Services | package | `org.springframework.boot:spring-boot-starter-webservices` | 0.8 | 0.9 | 0.6 | |
| integration.email | Spring Boot Mail | package | `org.springframework.boot:spring-boot-starter-mail` | 0.95 | 1.0 | 0.8 | |
| integration.push | Push gateway client behind an interface (which push service is used is an open question for the report) | custom | | 0.6 | | 0.8 | |
| document.pdf | OpenPDF (LGPL: check the policy) | package | `com.github.librepdf:openpdf` | 0.7 | 0.9 | 0.7 | |
| document.storage | Azure Blob Storage behind a `DocumentStore` interface | custom | | 0.7 | | 0.7 | |
| api.rest | Spring MVC controllers with the Appian web API's paths | builtin | | 0.95 | | | |
| security.groups | Spring Security with Azure AD group claims (mapping reviewed) | package | `org.springframework.boot:spring-boot-starter-security-oauth2-resource-server` | 0.9 | 1.0 | 0.5 | always |
| security.api-key | `OncePerRequestFilter` checking the API key header | builtin | | 0.85 | | | |
| security.api-key | Spring Security OAuth2 resource server (JWT) | package | `org.springframework.boot:spring-boot-starter-security-oauth2-resource-server` | 0.7 | 1.0 | 0.5 | |
| security.service-account | Client-credentials token validated by Spring Security | builtin | | 0.85 | | | |
| security.oauth | Spring Security OAuth2 client | package | `org.springframework.boot:spring-boot-starter-security-oauth2-client` | 0.9 | 1.0 | 0.6 | |
| security.current-user | SecurityContext principal (Azure AD token) | builtin | | 0.95 | | | |
| time.clock | `java.time.Clock` injected as a bean | builtin | | 0.95 | | | |

Spring Boot 4 support, from the published build files in December 2026: Operaton 2.2.3 is built with Boot 4.1, Flowable
8.0.0 with Boot 4.0, Camunda 8.10 with Boot 4.1 (from 8.10 the artifact is `camunda-spring-boot-starter`). Temporal 1.42.0
still names Boot 2.7. None names 4.2: the scaffold check must start the application with the engine.

Process models that need no engine (a few steps, no timers, no human tasks) are better as plain services: decide per
process model using the criteria of the programme's architecture document when there is one; otherwise
apply the rule in this paragraph and record it. All other process models use `architecture.bpm_engine`.
