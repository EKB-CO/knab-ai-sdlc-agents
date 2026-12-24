# Capability catalog: .NET to Spring Boot 4

Columns as in `<skill>/sources/react/capabilities.md`. `package` is a Maven coordinate without a version
(Boot starters are BOM-managed; pin others to a version compatible with the profile's Spring Boot 4 version and Java 21). `data.mongodb`
is taken from the profile's `architecture.mongodb_target`, never chosen here; the facade contract never changes.

| Capability | Option | kind | package | fit | compat | foot | review |
|---|---|---|---|---|---|---|---|
| api.rest | Spring MVC controllers with the ASP.NET routes and payloads | builtin | | 0.95 | | | |
| api.minimal | Spring MVC (Minimal API handlers become controller methods) | builtin | | 0.9 | | | |
| data.mongodb | Spring Data MongoDB (temporary, until PostgreSQL cut-over) | package | `org.springframework.boot:spring-boot-starter-data-mongodb` | 0.7 | 1.0 | 0.5 | always |
| data.mongodb | Spring Data JPA on PostgreSQL after the shared migration | builtin | | 0.85 | | | always |
| data.postgres | Spring Data JPA on PostgreSQL with Flyway | builtin | | 0.95 | | | |
| validation | Bean Validation (`jakarta.validation`) | builtin | | 0.95 | | | |
| di | Spring constructor injection, `@Service`, `@Repository` | builtin | | 0.95 | | | |
| http.client | Spring RestClient (`spring-boot-starter-restclient`) | builtin | | 0.95 | | | |
| http.client | OpenFeign | package | `org.springframework.cloud:spring-cloud-starter-openfeign` | 0.6 | 0.7 | 0.5 | |
| integration.appian | RestClient against the converted Java web APIs (endpoint map from `appian-spring`) | builtin | | 0.95 | | | always |
| security.jwt | Spring Security OAuth2 resource server | package | `org.springframework.boot:spring-boot-starter-security-oauth2-resource-server` | 0.9 | 1.0 | 0.5 | |
| security.api-key | `OncePerRequestFilter` checking the API key header | builtin | | 0.85 | | | |
| config | `application.yml` + `@ConfigurationProperties` | builtin | | 0.95 | | | |
| logging | SLF4J / Logback | builtin | | 0.95 | | | |
| workflow.orchestration | Host Appian-converted processes in this service | custom | | 0.7 | | | always |
| workflow.orchestration | Keep as a check orchestrator calling the process and applications API | builtin | | 0.8 | | | always |
| facade.mobile-contract | Identical paths, payloads and status codes for the mobile BFF surface | builtin | | 1.0 | | | always |

## Package to capability

`MongoDB.Driver`, `MongoDB.EntityFrameworkCore`, `MongoDB.Bson` data.mongodb; `Npgsql`,
`Npgsql.EntityFrameworkCore.PostgreSQL`, `Microsoft.EntityFrameworkCore` data.postgres;
`Microsoft.AspNetCore.Authentication.JwtBearer`, `System.IdentityModel.Tokens.Jwt`,
`Microsoft.AspNetCore.Authentication.OpenIdConnect` security.jwt; `FluentValidation`,
`FluentValidation.AspNetCore` validation; `Microsoft.Extensions.Http`, `Refit` http.client;
`Microsoft.Extensions.DependencyInjection` di; `Microsoft.Extensions.Configuration` config; `Swashbuckle.AspNetCore`
api.rest. Outbound calls tagged `appian: true` map to integration.appian; the workflow engine to
workflow.orchestration; `/mobile` routes to facade.mobile-contract. Anything else: `unknown:<package>`.
