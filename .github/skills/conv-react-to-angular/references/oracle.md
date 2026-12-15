# React oracle: the browser suite

Everything runs against a working copy of the original. Playwright is the tool; templates are in
[../assets/](../assets/): `playwright.config.mjs` and `fixtures.mjs`. Install `@playwright/test` and its Chromium
in the oracle working copy's tooling folder (`oracle/suite/`), not in the original app.

## 1. Run the original

1. Install with the project's package manager and frozen lockfile; build the app.
2. Serve the build with SPA fallback (any static server with history fallback). Proxy the API prefixes to the
   backend. The prefixes come from the app's own HTTP calls (`/records`, not only `/api`); record them in
   `oracle/environment.md`.
3. Backend: if the app has a server (same package or `../acme-api`), install and start it on a scratch database
   (`docker/compose.scratch.yaml`), loading the SQL from compose mounts or the repo's schema files and seeds. Use the
   original's env vars at their literal defaults. Record the commands, ports and env **names** in `environment.md`.
4. Smoke: open `/`, record that it rendered. If the original does not render, say so and stop: there is nothing to
   capture. The oracle stage is `blocked` with reason `oracle-unavailable`.

## 2. Stable selectors

Where an interactive element has no `data-testid`, add `<component>-<purpose>` ids **in the working copy only**
(commit them there as `capture: add data-testids`). The converter later keeps every id. Log them in
`oracle/testids.md`.

## 3. Crawl and generate

Visit every route in the inventory (fill route params from links or API ids). Per route record: headings, visible
test ids, buttons, links, inputs, `/api` calls, console errors, a screenshot. Generate:

- a content check per route (`routes.spec.ts`): headings and key elements present;
- one screenshot per route and viewport (`visual.spec.ts`, `toHaveScreenshot`) with volatile regions masked;
- flows (below).

## 4. Flows

Write 3 to 10 independent flows per route group in `flows.spec.ts`. Rules:

- Start the file with `import { expect, test } from './fixtures.mjs'` and wrap the tests in
  `test.describe('flows', () => { ... })`.
- Describe the app's **current** behaviour: it is the acceptance test for the rewrite. Use only user-visible
  selectors (`getByRole`, `getByText`, `getByPlaceholder`, `getByTestId` with the ids you added). Never CSS classes or
  component internals. Avoid assertions on text that changes between visits.
- Navigate inside a flow by clicking links (state such as a cart lives in memory; `page.goto` would reset it).
- Together the flows visit every route, call every API endpoint the source uses including at least one error answer,
  and submit every form once with valid and once with invalid input.
- Run each flow on the original. A failing flow gets **one** fix attempt, then it is dropped: a test the original fails
  describes behaviour that does not exist.

## 5. Network contract

`fixtures.mjs` records each test's API calls (method, path, query, body, status) and console errors to
`$ORACLE_LOG_DIR/<test>.json`. Those logs are the network contract the Angular app must reproduce.

## 6. Stability and floor

Run the whole suite `gates.behaviour.stability_runs` times (default 3) on fresh state. Broken and flaky tests stay in
`oracle/manifest.json` as `excluded` with the reason. Find volatile screenshot regions by a second crawl with a
shifted clock or reload and mask them. Check the suite floor (see `conv-quality-oracle` `references/oracle-gates.md`).

## 7. Baseline of the original's own tests

Run the existing unit tests ×N (`conv-quality-oracle`), record coverage (Vitest `--coverage`, Jest `--coverage`, or
`c8 node --test` for runners without a coverage plugin). An app without tests has 0%.
