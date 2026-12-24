# Working on the conversion kit

This folder is the conversion kit inside `knab-ai-sdlc-agents`. The agents, skills and instructions live in
the library's `.github/` and `java/` and convert small slices of an application with GitHub Copilot CLI or Desktop. There
is no runtime, no database and no orchestrator. Read [README.md](README.md) first.

## Rules for changing the kit

- There are two skills, always installed together: `.github/skills/convert` (stages, oracle, state, Angular) and
  `java/skills/java-spring-conversion` (the Spring target and the source-to-Spring rules, owned by the Java team, see
  [JAVA_MODULE.md](../docs/JAVA_MODULE.md)). Each has exactly one `SKILL.md`, its name equals the folder name and every
  Markdown file in it is linked from that `SKILL.md`. Do not add another skill for a stage, source or target.
- `java-spring-conversion` and `conv-backend-converter` exist only in the library's `java/` folder. The installers put them
  next to the rest of the kit.
- `<skill>` in a path means `convert`, `<spring>` means `java-spring-conversion`.
- Every agent name starts with `conv-` and is unique. Never reuse a name of the `knab-ai-sdlc-agents`
  library (`net-to-java-migration`, `appian-*`, `java-best-practices`).
- Agents stay lean (about 25 lines). Procedures live in `stages/`, knowledge per source in
  `sources/` (Spring kinds: in `java-spring-conversion`), per target in `targets/`, detail in `references/`; all are loaded on demand. Do not copy a skill body into an agent, an instruction or a prompt.
- Follow GitHub Copilot formats only: nothing may depend on another assistant.
- The two skill folders need nothing outside themselves, and links between them are relative (`../java-spring-conversion/`).
  Frontend slices must keep working when only `convert` is present.
  A user-level install copies only the `agents` and `skills` folders of `.github` and `java`.
- Stack: Java 21, Spring Boot 4, Jackson 3, Gradle wrapper (never Maven), PostgreSQL, Angular with signals. Do not leak
  Spring Boot 3, Jackson 2 or Maven specifics into this kit. The exact Spring Boot version is only in
  `templates/conversion.profile.yaml`; the quality tools are a tested set in `<spring>/targets/spring/versions.json`.
- Helper scripts are dependency-free Node (ES modules, `node:test`). No secrets, and no network access except
  `scaffold-spring.mjs`, which calls Spring Initializr.
- Never put credentials, tokens or customer data in any file.
- Mark Copilot behaviour you could not check in a real client as unverified in `docs/TEAM_GUIDE.md`.

## Checks

From the library root, run `python3 scripts/check_library.py`. It installs the kit into a temporary project and runs
`verify-conv-kit.mjs` (structure, names, links, size budgets) and every `*.test.mjs` there. Do not commit, tag
or push unless the owner asks.
