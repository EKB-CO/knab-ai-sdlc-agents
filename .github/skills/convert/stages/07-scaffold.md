# Scaffold (stage `scaffold`)

Create the empty target project with every quality gate wired, before any unit is converted. Owner: `conv-lead`.

| Kind | Procedure |
|---|---|
| `node-spring`, `dotnet-spring`, `appian-spring` | [targets/spring/overview.md](../../java-spring-conversion/targets/spring/overview.md), section Scaffold: run `<spring>/scripts/scaffold-spring.mjs` |
| `react-angular`, `appian-angular` | [targets/angular/overview.md](../targets/angular/overview.md), section Scaffold |

`appian-angular` also needs the typed client from [upstream.md](../sources/appian-ui/upstream.md).

A later slice of a queue finds the target scaffolded. Do not scaffold again: run the target's full check, record the
versions it already uses in `run.json`, and continue. A failing check is a problem of the earlier slice.

Exit: the target builds empty with all quality gates wired, and the versions are recorded in `run.json` `versions`.
