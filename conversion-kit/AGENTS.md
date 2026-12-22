# Working on the conversion kit

This folder is the conversion kit inside `knab-ai-sdlc-agents`. The agents, skills and instructions live in
the library's `.github/` and convert small slices of an application with GitHub Copilot CLI or Desktop. There
is no runtime, no database and no orchestrator. Read [README.md](README.md) first.

## Rules for changing the kit

- There is one skill, `.github/skills/convert`, with exactly one `SKILL.md`. Its name equals the folder name and every
  Markdown file in it is linked from `SKILL.md`. Do not add a second skill for a stage, source or target.
- Every agent name starts with `conv-` and is unique. Never reuse a name of the `knab-ai-sdlc-agents`
  library (`net-to-java-migration`, `appian-*`, `java-best-practices`).
- Agents stay lean (about 25 lines). Procedures live in `stages/`, knowledge per source in
  `sources/`, per target in `targets/`, detail in `references/`; all are loaded on demand. Do not copy a skill body into an agent, an instruction or a prompt.
- Follow GitHub Copilot formats only: nothing may depend on another assistant.
- The skill folder is self-contained: scripts, templates and assets it needs are inside it, and links are relative.
  A user-level install copies only `.github/agents` and `.github/skills`.
- Stack: Java 21, Spring Boot 3, Gradle wrapper (never Maven), PostgreSQL, Angular with signals. Do not leak
  Spring Boot 4, Jackson 3 or Maven specifics from the AI Factory into this kit.
- Helper scripts are dependency-free Node (ES modules, `node:test`). No network access, no secrets.
- Never put credentials, tokens or customer data in any file.
- Mark Copilot behaviour you could not check in a real client as unverified in `docs/TEAM_GUIDE.md`.

## Checks

From the library root, run `node conversion-kit/scripts/verify-conv-kit.mjs` (structure, names, links, size
budgets). Script tests are `*.test.mjs` next to their scripts and run with `node --test`. Do not commit, tag
or push unless the owner asks.
