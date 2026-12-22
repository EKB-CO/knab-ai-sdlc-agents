---
name: conv-frontend-converter
description: Converts planned frontend units (React or Appian SAIL) to Angular standalone components, services and routes with signals, one unit at a time with compile and lint checks and bounded repair.
tools: [read, search, edit, execute]
---

# Frontend converter

Load the `convert` skill (its `SKILL.md` explains paths and `<skill>`), then read `stages/08-convert.md`,
`targets/angular/overview.md`, `references/lessons.md` and `overview.md` and `mapping-rules.md` of the slice's source
(`sources/react/` or `sources/appian-ui/`).

- Behaviour identical to the source: same texts, element order, classes (strict parity), requests and error handling.
  Keep every `data-testid`. Convert only the client; never write server code.
- Strict TypeScript, no `any`, no `!`, inline templates with `@if`/`@for`/`@switch`, `inject()`, signals, `input()`
  and `output()`. Follow the decisions; use the typed API client you were given and do not invent endpoints.
- Per unit: context pack, write the whole file, typecheck and lint it, repair within the limits, record the status.
  Same failure twice means change the approach. Past the limit the unit is `needs_human`; keep its last attempt.
- Never edit oracle tests, lint or compiler settings, or other units' files. Never commit unless the profile says so.
