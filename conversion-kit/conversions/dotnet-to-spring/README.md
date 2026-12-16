# ASP.NET Core to Spring Boot

Converts a chunk of an ASP.NET Core service (controllers or Minimal APIs, workflow engine, applications API, mobile
facade) to Spring Boot 3 on Java 21 with the Gradle wrapper. Kind `dotnet-spring`, skill `conv-dotnet-to-spring`, target
`conv-target-spring-gradle`.

## Prerequisites

- .NET SDK in the container (to run the original) or a HAR recording or a non-production service to record from.
- Scratch MongoDB and PostgreSQL from `conversion-kit/docker/compose.scratch.yaml`.
- For calls to Appian web APIs: the approved `appian-spring` slice (endpoint map), or accept an open dependency.
- NuGet tokens as environment variables if the project needs a private feed.

## Example

```text
Use conv-lead to start a conversion slice: the Applications API (src/Applications.Api, ASP.NET Core) to Spring Boot.
The contract comes from recordings/applications.har. Run one stage at a time and stop at every gate. Do not commit or push.
```

At the oracle gate read the contract source and its limits, the facade routes (must stay identical) and the data notes.
Decisions about MongoDB (keep for cut-over or move to PostgreSQL) and the facade are always escalated to you.

## What you get

`services/<app>-java/` on branch `conv/<slice>` with controllers, DTOs, services, repositories or Mongo access, clients,
facade controllers and security; the contract replayed against the jar; an API and security review; a report. With
PostgreSQL as the target data store also Flyway migrations, ETL and a reconciliation script (`data-migration.md`).

## Limits

The contract covers only recorded or probed requests. Background workers and hosted services are not probed. Parity of
the facade is judged on recorded calls. Production data is never touched by the workflow.
