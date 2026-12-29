# ASP.NET Core to Spring Boot

Converts a chunk of an ASP.NET Core service (controllers or Minimal APIs, workflow engine, applications API, mobile
facade) to Spring Boot 4 on Java 21 with the Gradle wrapper. Kind `dotnet-spring`, source `sources/dotnet/` and target
`targets/spring/`, both in the `java-spring-conversion` skill.

## Prerequisites

- The .NET original is never started, so no .NET SDK is needed. A HAR recording or a non-production service to record from is
  strongly recommended; without one the expected answers are derived from the C# code and the report says so.
- For the converted app: scratch MongoDB and PostgreSQL from `conversion-kit/docker/compose.scratch.yaml`.
- For calls to Appian web APIs: the completed `appian-spring` slice (endpoint map), or accept an open dependency.

## Example

```text
Use conv-lead to convert the whole Applications API (src/Applications.Api, ASP.NET Core) to Spring Boot.
The contract comes from recordings/applications.har. Run continuously until done or blocked. Do not commit or push.
```

Without a recording leave out the sentence about the contract.

At the oracle gate read the contract source and its limits, the facade routes (must stay identical) and the data notes.
Decisions about MongoDB (keep for cut-over or move to PostgreSQL) and the facade are always escalated to you.

## What you get

`services/<app>-java/` on branch `conv/<slice>` with controllers, DTOs, services, repositories or Mongo access, clients,
facade controllers and security; the contract replayed against the jar; an API and security review; a report. With
PostgreSQL as the target data store also Flyway migrations, ETL and a reconciliation script (`data-migration.md`).

## Limits

The contract covers only recorded or derived requests. A derived answer is our reading of the code, not observed behaviour. Background workers and hosted services are not probed. Parity of
the facade is judged on the contract; record these routes when you can. Production data is never touched by the workflow.
