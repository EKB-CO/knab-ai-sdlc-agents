# Scaffold (stage `scaffold`)

Create the empty target project with every quality gate wired, before any unit is converted. Owner: `conv-lead`.

| Kind | Procedure |
|---|---|
| `node-spring`, `dotnet-spring`, `appian-spring` | [targets/spring/overview.md](../targets/spring/overview.md), section Scaffold |
| `react-angular`, `appian-angular` | [targets/angular/overview.md](../targets/angular/overview.md), section Scaffold |

`appian-angular` also needs the typed client from [upstream.md](../sources/appian-ui/upstream.md).

Exit: the target builds empty with all quality gates wired, and the versions are recorded in `run.json` `versions`.
