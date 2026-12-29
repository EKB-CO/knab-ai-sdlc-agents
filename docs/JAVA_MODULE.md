# Java and Spring module

The Java team owns these assets. They live only in [`java/`](../java/README.md); the installers combine that folder with
`.github/`. This page and `migrations/net-to-java/` belong to the team too, but are not installed.
[`.github/CODEOWNERS`](../.github/CODEOWNERS) requests the team's review for every change to them.

| Asset | Purpose |
|---|---|
| agents `java-developer`, `java-reviewer` | everyday Java work and pull request review |
| skill `java-best-practices` | coding, testing and infrastructure standards |
| skill `java-lint` | Spotless, Checkstyle and Error Prone on the changed files of a Gradle project |
| skill `java-spring-conversion` | Spring side of the conversion kit: scaffold, layout, code style, checks, and per source (Node, .NET, Appian logic) how to read it and map it to Spring |
| skill `java-appian-generation` | the Java step of the Appian to Java + Angular migration |
| agent `conv-backend-converter` | writes the Spring code of a conversion; started by `conv-lead` |
| agent and skill `net-to-java-migration`, `migrations/net-to-java/` | .NET to Java with approval gates |
| `java/instructions/`: `java/`, `java.instructions.md`, `testing.instructions.md` | path-scoped Java and test rules |

Not in the module: the `convert` skill (stages, replay, state, Angular), the rest of the Appian to Java + Angular pipeline
(discovery, analysis, architecture, plan, Angular, review), and the Java CI templates in `templates/client-repo/`.

## Two routes from Appian to Java

| | Backend only | Java + Angular |
|---|---|---|
| Start with | agent `conv-lead`, kind `appian-spring` | agent `appian-to-java-angular-migration` |
| Input | an Appian export and a web API recording | live Appian, read-only, through the Dev MCP server |
| Skills | `convert`, `java-spring-conversion` | `appian-to-java-angular-migration`, `java-appian-generation`, `java-best-practices` |
| Java is written by | `conv-backend-converter` | `java-developer` |
| Spring Boot | 4 | 3 by default |

The routes have different rules and package layouts, so do not mix their skills in one application.

## Changing it

- Edit in `java/` and run the installer again. Never add a second copy in `.github/`: the installers refuse duplicates.
- Name a new Java agent or skill `java-<purpose>`. CODEOWNERS covers everything in `java/`.
- Do not rename existing agents or skills. The headless adapter, `templates/client-repo/stacks/java.json`, the preflight script
  and `conv-lead` use the names.
- `java-spring-conversion` has an interface with `convert`. Agree a change to any of these with the owner of the conversion kit:
  - file paths that `convert` or a `conv-` agent mentions as `<spring>/...`
  - rule ids in `mapping-rules.md` and capability keys in `capabilities.md`, which existing `.conversion/` folders contain
  - the export `validateSpringStructure`, which `conv-state.mjs` calls, and the command lines of the three scripts
- `java-appian-generation` is the procedure `java-generation` in `stages.json` of the Appian pipeline. Agree changes to its inputs,
  outputs or name with the owner of that pipeline.
- `java-spring-conversion` in turn uses the profile, `quality-gates.md` and `coverage-summary.mjs` of `convert`, and its tests use
  `convert/scripts/_testing-domains.mjs`.

## Checks

```bash
python3 scripts/check_library.py               # installs .github/ and java/ together, then all node tests
python3 scripts/test_install_local_assets.py
python3 scripts/test_install_pipeline.py
```

Do not run the kit verifier or the skill tests directly in the library: they need `convert` and `java-spring-conversion`
side by side, which only an installation has.
