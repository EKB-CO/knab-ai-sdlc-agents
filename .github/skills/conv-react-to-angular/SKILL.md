---
name: conv-react-to-angular
description: Kind knowledge for converting a slice of a React app to Angular (standalone, signals, Tailwind) - inventory, browser-suite oracle, mapping rules, capability catalog, server-file handoff and stage deltas. Load with conv-workflow for any react-angular slice.
---

# React to Angular (`react-angular`)

Frontend slice. Converts the client only; server code is context and goes to `handoff.json` for a `node-spring` slice.
Target: `conv-target-angular`. Same stage order as `conv-workflow`; this page lists what is specific.

| Stage | What is specific | Where |
|---|---|---|
| prerequisites | npm registry tokens, `.npmrc`, env reads, API prefixes, backend the app talks to | `conv-prerequisites` |
| discovery | components, hooks, routes, stores, API calls, features per file, capability keys | [inventory](references/inventory.md) |
| oracle | run the original, Playwright flows, screenshots, network contract, data-testids | [oracle](references/oracle.md) |
| decide | npm dependency to Angular capability | [capabilities](references/capabilities.md) |
| plan | one unit per file, kinds `module api store hook component page routing`, rules attached by facts | [mapping rules](references/mapping-rules.md) |
| convert, verify | rules above, strict parity, incremental route checks, visual bands | `conv-convert-loop`, `conv-verify-triage` |

## Slice and pairing rules

- A slice is a route group plus the components, hooks, stores and API services those routes need. Internal workspace
  packages the slice imports come into scope: convert them with the app or turn them into an Angular library (a
  planning decision recorded at the oracle gate).
- Next.js and Remix special cases (server rendering, file-system routing): flag at intake; route handlers and
  `'use server'` files are server code.
- Backend first when a `node-spring` slice exists for the same application: point the profile's API proxy at the
  converted Spring app. Later, run the combined check (converted Angular on converted Spring with the suite recorded
  on the original React app).
- `data-testid` attributes: keep every one. Missing ones were added only in the oracle's working copy; the converter adds
  the same ids to the Angular templates.

## Rules of thumb

- Strict parity is the default: same elements, classes and texts; styling decisions that would replace the original
  stylesheets are not applied; visual differences go back to the converter and fail verify.
- `process.env` and `import.meta.env` values become `src/environments/environment*.ts` values.
- Server files found in the client tree are listed in `handoff.json`; never converted here.
