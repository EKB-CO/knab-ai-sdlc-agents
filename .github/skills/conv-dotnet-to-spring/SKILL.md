---
name: conv-dotnet-to-spring
description: Kind knowledge for converting a slice of an ASP.NET Core service (controllers, Minimal APIs, workflow engine, applications API, mobile facade) to Spring Boot 3 on Java 21 - inventory, recorded contract oracle (HAR, live or started original), mapping rules, capability catalog, MongoDB to PostgreSQL artifact and stage deltas. Load with conv-workflow for any dotnet-spring slice.
---

# ASP.NET Core to Spring Boot (`dotnet-spring`)

Backend slice with the same shape as `node-spring`: a recorded HTTP contract is the acceptance test. Target:
`conv-target-spring-gradle`. Differences from `conv-node-to-spring`:

| Stage | What is specific | Where |
|---|---|---|
| prerequisites | NuGet sources and tokens, `global.json`, `TargetFramework`, appsettings keys, MongoDB and Postgres versions | `conv-prerequisites` |
| discovery | routes, models, services, DI registrations, Mongo collections, config keys, outbound HTTP (Appian calls tagged) | [inventory](references/inventory.md) |
| oracle | contract from a HAR, a live non-production service, or the original started in a .NET container on scratch services | [oracle](references/oracle.md) |
| decide | NuGet package to capability; MongoDB and the facade contract always go to a human | [capabilities](references/capabilities.md) |
| plan | units: `controller dto service repository client facade middleware security` | [mapping rules](references/mapping-rules.md) |
| data | MongoDB to PostgreSQL is a slice-level artifact | [mongo-to-postgres](references/mongo-to-postgres.md) |

## Slice and pairing rules

- The **mobile facade contract must stay identical**: paths under `/mobile`, payload fields and status codes. Recorded
  calls are the acceptance test. Only the downstream base URL changes when calls used Appian web APIs.
- Calls tagged as Appian web APIs are repointed with the endpoint map of the approved `appian-spring` slice
  (`run.json` `upstream`). Without that slice, keep the path and make the base URL a property, and record the open
  dependency.
- All .NET and Appian sources of one programme belong to one project so they share decisions and the cross-app inventory
  (shared Mongo collections, facade to Appian links, risks). Keep `.conversion/decisions-precedent.md` project-wide.
- Class libraries and worker services without HTTP endpoints are outside this kind: ask.
