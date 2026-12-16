# Conversions

One guide per kind. Every kind runs the same stages ([docs/WORKFLOW.md](../docs/WORKFLOW.md)) with the same agent,
`conv-lead`; only the oracle, the inventory and the mapping rules differ.

| Kind | Guide | Kind skill |
|---|---|---|
| `react-angular` | [react-to-angular](react-to-angular/README.md) | `conv-react-to-angular` |
| `node-spring` | [node-to-spring](node-to-spring/README.md) | `conv-node-to-spring` |
| `dotnet-spring` | [dotnet-to-spring](dotnet-to-spring/README.md) | `conv-dotnet-to-spring` |
| `appian-spring` | [appian-logic-to-spring](appian-logic-to-spring/README.md) | `conv-appian-logic-to-spring` |
| `appian-angular` | [appian-ui-to-angular](appian-ui-to-angular/README.md) | `conv-appian-ui-to-angular` |

Order when you convert both sides of one application: backend first (`node-spring`, `dotnet-spring`, or
`appian-spring`), then the frontend (`react-angular`, or `appian-angular` after `appian-spring`). Details in
[conv-intake-router](../../.github/skills/conv-intake-router/SKILL.md).

Not covered by the kit: merging several converted Angular or Spring apps into one, and generating CI/CD for the
result. In the AI Factory these are separate pipelines; here they are left to the team's own Jenkins and repository
setup (see the `knab-ai-sdlc-agents` library for the CI side).
