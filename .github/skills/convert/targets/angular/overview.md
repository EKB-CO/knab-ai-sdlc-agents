# Angular target

Used by `react-angular` and `appian-angular` slices. The stack is decided by the profile (`target.frontend`);
this file is how to build it and what "done" means.

## Scaffold (stage `scaffold`, owner `conv-lead`)

1. Resolve the Angular major (profile `version: latest` means the latest stable at intake; record it)
   and record it with the CLI version in `run.json` under `versions`.
2. Generate in the target path (`apps/{app}-angular` by default):
   `npx @angular/cli@<major> new app --style=tailwind --routing --ssr=false --zoneless --skip-git --ai-config=none --defaults`
   then move the output to the target path. Do not hand-write what the CLI generates.
3. Overlay the files in [assets/](assets/): `tsconfig*.json` (strict, strict templates, extended diagnostics as errors),
   `eslint.config.mjs`, `stylelint.config.mjs`, `prettierrc.json` as `.prettierrc`, `proxy.conf.json` (API proxy to the
   backend, default port 8080), `app.config.ts` (HTTP client and router with input binding), `app.spec.ts`; set
   `app.html` to `<router-outlet />` and `app.routes.ts` to an empty `Routes` array (the converted route table
   replaces it). Merge the scripts of [package.delta.json](assets/package.delta.json) and install the listed dev
   dependencies at their latest compatible versions.
4. **Strict parity** (profile `quality.parity: strict`, default): copy every stylesheet the original client imports to
   `original-styles/` (same folder layout; also files referenced by relative `url()`), list them in `angular.json`
   `styles` in the original order, with package stylesheets at the **source** version, and do not import Tailwind's
   base styles. Apps that already use Tailwind, and `quality.parity: restyle`, use the template's Tailwind setup.
5. Install pinned packages from the decisions (`decisions.md`, "Pinned packages"); write a registry entry as
   `//host/:_authToken=${NPM_TOKEN}` in `.npmrc` (variable reference only).
6. Prove it builds empty: `npm run typecheck`, `npm run lint`, `npm run lint:styles`, `npm run format:check`,
   `npm run build`, `npm test`. Record versions and results; `scaffold` is `passed` only when all are green.

## Conventions the converter relies on

- Standalone components (default, no `standalone: true`), signals, zoneless change detection, `inject()`, built-in
  control flow, inline templates, `input()`/`input.required()`/`output()`, `computed()`, `effect()` only to sync with the
  outside. Angular 20+ naming: `export class ProductCard` (no `Component` suffix), selector `app-<kebab-name>`.
- No `any`, no non-null assertions, explicit exported return types, complexity at most 10, sorted named imports.
- Unit checks, quality gates and test rules: see `stages/08-convert.md` and `stages/10-quality.md`.
- Every `data-testid` of the source is kept.

More detail and the per-unit typecheck configuration: [scaffold.md](scaffold.md).
