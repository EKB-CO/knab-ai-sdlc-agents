# Discovery (stage `discovery`)

Purpose: know exactly what the slice contains, from the code, before anything is decided or converted. Read the files;
do not guess from names. Prefer the project's own tools (`tsc --listFiles`, `rg`, `dotnet` project files, the build
tool's dependency report) over reading by eye when the slice is larger than a few files. The inventory
procedure per source is in `sources/<source>/inventory.md` (Spring kinds: `<spring>/sources/<source>/inventory.md`); this page is what every kind records.

## Outputs

- `inventory.json`: machine-readable, one entry per file or object in scope. Fields: `id`, `path`, `kind`
  (kinds below), `exports`, `imports` (internal and external), `facts` (features the mapping rules key on),
  `depends_on` (inventory ids). Keep it complete for the scope and omit everything outside it.
- `inventory.md`: counts, stack summary, risk flags (very large files, unusual libraries, SSR, dynamic imports,
  reflection, generated code), open questions.
- `handoff.json`: files, packages or routes that belong to the other side. Frontend slice: server files and server
  packages. Backend slice: static assets and client files it must not convert. Format:
  `{ "files": [{"path": "...", "reason": "imports express"}], "packages": ["express"] }`.

- `ledger.json` (backends): run `node <skill>/scripts/logic-ledger.mjs refresh .conversion/<slice>` after `handoff.json`
  exists. Then **read every source file it names line by line**, add the business rules and note each file in `reviewed`
  ([logic-ledger](../references/logic-ledger.md)). The ledger, not your memory, is the list of what must be converted.

## Unit kinds

- Angular targets: `module` (utilities, types), `api`, `store`, `hook`, `component`, `page`, `routing`. For Appian UI:
  `interface`, `page`, `task-form`, `record-view`, `routing`.
- Spring targets: `entity`, `dto`, `repository`, `service`, `middleware`, `controller`, `global`, `module`.
  Appian logic adds `client`, `process`, `security`. .NET adds `facade`.
- Skipped with a reason: tests, tooling config, barrels and the entry point (the scaffold owns it), connection pools
  (they become configuration), ORM entity files (entities come from the schema).

## Scope discipline

Start from the slice's scope list, add the files they import (transitively) that live in the same side, and stop at
the boundary: files outside the slice that the scope uses are `context` (their exported signatures are recorded, not
converted). A dependency inside the same side but outside the slice is marked `external-unit`: the plan treats it as
already converted or stubbed, with the choice recorded in
`inventory.md` (default: stubbed from its signatures).

## Stack facts to record

Package manager and workspace tool; framework and build tool; language (JS or TS ratio); routing, state, data
fetching, forms, styling, i18n, env access, existing tests (framework and count). For servers: routes with full
paths (mount prefixes included), methods, parameters, body shapes and validation, status codes a handler can send,
middleware order, SQL strings (table, operation, columns), ORM access, env vars with literal defaults. Map each
external dependency to a **capability key** using `sources/<source>/capabilities.md`
(Spring kinds: `<spring>/sources/<source>/capabilities.md`); the decide stage works from those keys.

## Exit

`discovery` is `passed` when every in-scope file is classified as a unit candidate or skipped with a reason, the
dependency graph has no unexplained gaps, the handoff file exists (even if empty), and
`logic-ledger.mjs check --stage discovery` passes (backends). Record unanswered questions
in `inventory.md`; choose conventional local defaults for the ones that change the plan, or block only when no safe
default exists.
