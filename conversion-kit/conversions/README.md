# Conversions

One guide per kind. Every kind runs the same stages ([docs/WORKFLOW.md](../docs/WORKFLOW.md)) with the same agent,
`conv-lead`; only the oracle, the inventory and the mapping rules differ.

| Kind | Guide | Source folder in the `convert` skill |
|---|---|---|
| `react-angular` | [react-to-angular](react-to-angular/README.md) | [sources/react/](../../.github/skills/convert/sources/react/overview.md) |
| `node-spring` | [node-to-spring](node-to-spring/README.md) | [sources/node/](../../.github/skills/convert/sources/node/overview.md) |
| `dotnet-spring` | [dotnet-to-spring](dotnet-to-spring/README.md) | [sources/dotnet/](../../.github/skills/convert/sources/dotnet/overview.md) |
| `appian-spring` | [appian-logic-to-spring](appian-logic-to-spring/README.md) | [sources/appian-logic/](../../.github/skills/convert/sources/appian-logic/overview.md) |
| `appian-angular` | [appian-ui-to-angular](appian-ui-to-angular/README.md) | [sources/appian-ui/](../../.github/skills/convert/sources/appian-ui/overview.md) |

Order when you convert both sides of one application: backend first (`node-spring`, `dotnet-spring`, or
`appian-spring`), then the frontend (`react-angular`, or `appian-angular` after `appian-spring`). Details in
[the intake stage](../../.github/skills/convert/stages/01-intake.md).

Not covered by the kit: merging several converted Angular or Spring apps into one, and generating CI/CD for the
result. In the AI Factory these are separate pipelines; here they are left to the team's own Jenkins and repository
setup (see the `knab-ai-sdlc-agents` library for the CI side).
