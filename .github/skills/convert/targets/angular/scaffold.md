# Angular scaffold details

## What the strict setup enforces

- `npm run typecheck`: strict TypeScript for app and specs. Unchecked indexed access requires a missing-value check;
  exact optional properties distinguish an absent key from `undefined`; overrides must be explicit; indexed properties
  use bracket notation; switch cases cannot fall through.
- Angular checks template expressions, injection parameters and input access modifiers; extended diagnostics are
  errors, so template issues fail the typecheck.
- `npm run lint`: type-aware strict and stylistic TypeScript rules, Angular rules and template accessibility checks;
  forbids explicit `any` and non-null assertions, requires explicit exported return types, sorts named imports,
  limits complexity to 10.
- `npm run lint:styles`: Stylelint Standard; string `@import` notation.
- `npm run format:check`: Prettier, including Angular HTML.

## Per-unit typecheck config (not committed)

`tsconfig.unit-check.json` in the app root:

```json
{
  "extends": "./tsconfig.app.json",
  "include": [],
  "files": ["src/app/store/cart-store.ts", "src/app/shared/money.ts"]
}
```

List the unit's file and the already converted files it imports. Run `npx ngc -p tsconfig.unit-check.json --noEmit`.
Add it to `.gitignore`.

## Route shell for incremental checks

For the incremental route check, keep a temporary `app.routes.ts` that lazy-loads only the converted pages
(`loadComponent: () => import('./pages/cart-page').then((m) => m.CartPage)`); the final route table replaces it
in the last unit of the slice.

## Coverage

Make the unit-test run emit `lcov` and text reports (check `ng test --help` of the installed version for the exact
coverage options) so `coverage-summary.mjs --lcov coverage/lcov.info` can read it.

## Upgrading Angular

Regenerate with the CLI command in SKILL.md, reapply the overlay, keep the lockfile of the slice. The factory's template
at the time of writing used Angular 22 with TypeScript 6, ESLint 10 and Vitest 5; treat those as a data point, not a pin.
