# Context pack per unit

Assemble this before writing a line. It is what the factory gave its converter; give yourself the same.

- **Target stack text**: from the profile (Java 21, Spring Boot 4, Gradle; Angular major, Tailwind, parity).
- **Unit**: id, kind, source files (read them), target path(s).
- **Rules**: the text of every `mapping_rules` id of the unit, from `sources/<source>/mapping-rules.md` (Spring kinds: `<spring>/sources/<source>/mapping-rules.md`), plus the target's conventions
  (`targets/angular/overview.md`, `<spring>/targets/spring/overview.md` and always `<spring>/targets/spring/code-style.md`).
- **Ledger items** (backend): every endpoint, function, message and rule of the unit's source files from `ledger.json`.
  This is the checklist of the unit.
- **Decisions**: only for packages the unit imports (pinned package and version, or the builtin or custom choice).
- **Dependencies**: for each dependency unit that is done: its import path and its **public API**. If the converted
  file is 120 lines or fewer, read it whole; otherwise only its exported signatures (Angular: `export` members and
  `@Component` selectors and inputs; Java: public types and method signatures).
- **Callers** (backend): units that depend on this one, so the public API stays compatible.
- **Oracle evidence**:
  - Frontend: the route's behaviour tests and screenshots, the recorded network calls of the page.
  - Backend: the recorded request and response pairs of the unit's routes (up to 12; every error shape for the
    `global` unit, the 401 pairs for `middleware`), the tables the unit touches with columns, types, nullability and
    defaults.
- **Acceptance criteria**: `test-plans/<unit>.json`.
- **Lessons**: `lessons.md` and the seeds in `references/seed-lessons.md` for this kind.
- **Team instructions**: the user's free-text instructions for this slice and the profile's replacements. They never
  override the frozen oracle, the schema or the quality baselines.
- **On a redo**: the reviewer's comment and the previous attempt. After repeated failures: the attempt history.
- **Styles** (frontend, strict parity): the original stylesheets copied to `original-styles/`.
