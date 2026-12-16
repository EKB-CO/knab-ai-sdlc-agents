# Working on the conversion kit

This folder is the conversion kit inside `knab-ai-sdlc-agents`. The agents, skills and instructions live in
the library's `.github/` and convert small slices of an application with GitHub Copilot CLI or Desktop. There
is no runtime, no database and no orchestrator. Read [README.md](README.md) first.

## Rules for changing the kit

- Every agent and skill name starts with `conv-` and is unique. Never reuse a name of the `knab-ai-sdlc-agents`
  library (`net-to-java-migration`, `appian-*`, `java-best-practices`).
- Agents stay lean (about 25 lines). Procedures live in skills; long knowledge lives in a skill's
  `references/` and is loaded on demand. Do not copy a skill body into an agent, an instruction or a prompt.
- A skill folder is self-contained: scripts, templates and assets it needs are inside it, and links are relative.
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
