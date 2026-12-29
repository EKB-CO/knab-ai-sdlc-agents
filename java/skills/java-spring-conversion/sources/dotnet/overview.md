# ASP.NET Core to Spring Boot (`dotnet-spring`)

Backend slice with the same shape as `node-spring`: an HTTP contract is the acceptance test. The original is read, **never
started, built or tested**. Target:
`<spring>/targets/spring/overview.md`. Differences from `sources/node/overview.md`:

| Stage | What is specific | Where |
|---|---|---|
| prerequisites | contract source (HAR, live service or none), NuGet packages, `global.json`, `TargetFramework`, appsettings keys, MongoDB and Postgres versions | `<skill>/stages/02-prerequisites.md` |
| discovery | routes, models, services, DI registrations, Mongo collections, config keys, outbound HTTP (Appian calls tagged) | [inventory](inventory.md) |
| oracle | contract from a HAR or a live non-production service; what they do not cover is derived from the C# code | [oracle](oracle.md) |
| decide | NuGet package to capability; MongoDB target comes from the profile; the facade contract never changes | [capabilities](capabilities.md) |
| plan | units: `controller dto service repository client facade middleware security` | [mapping rules](mapping-rules.md) |
| data | MongoDB to PostgreSQL is a slice-level artifact | [mongo-to-postgres](mongo-to-postgres.md) |

## Slice and pairing rules

- The **mobile facade contract must stay identical**: paths under `/mobile`, payload fields and status codes. The
  contract is the acceptance test. Only the downstream base URL changes when calls used Appian web APIs.
- Calls tagged as Appian web APIs are repointed with the endpoint map of the completed `appian-spring` slice
  (`run.json` `upstream`). Without that slice, keep the path and make the base URL a property, and record the open
  dependency.
- All .NET and Appian sources of one programme belong to one project so they share decisions and the cross-app inventory
  (shared Mongo collections, facade to Appian links, risks). Keep `.conversion/decisions-precedent.md` project-wide.
- Class libraries that the service uses are part of its source. Hosted services inside it are converted (`@Scheduled`) and
  proven by tests. A worker service without any HTTP endpoint is outside this kind: record it as unsupported and stop.
