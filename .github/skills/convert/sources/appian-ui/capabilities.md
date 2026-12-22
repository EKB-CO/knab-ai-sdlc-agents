# Capability catalog: Appian UI to Angular

Columns as in `sources/react/capabilities.md`. `review: always` records the choice as a risk
in `gates/decisions.md`. `security.groups` comes from the profile's `architecture.group_mapping`.

| Capability | Option | kind | package | fit | compat | foot | review |
|---|---|---|---|---|---|---|---|
| ui.component-library | Angular Material (maps well to SAIL grids, dialogs and forms) | package | `@angular/material` | 0.7 | 1.0 | 0.4 | always |
| ui.component-library | PrimeNG (rich data tables and forms close to Appian record lists and task forms) | package | `primeng` | 0.75 | 0.9 | 0.45 | always |
| ui.component-library | Knab Appian Style Library (only if the project has it and the `appian-style-library` skill is installed) | custom | | 0.95 | | 0.7 | always |
| ui.component-library | Client design system (when available; escalate until the package name and version are known) | custom | | 0.95 | | 0.7 | always |
| ui.component-library | Rebuild with Tailwind only (more work, full visual control) | custom | | 0.6 | | 0.95 | always |
| ui.grid | CDK table + Tailwind | builtin | | 0.7 | | | |
| ui.grid | Angular Material table | package | `@angular/material` | 0.8 | 1.0 | 0.4 | |
| ui.form | Angular Reactive Forms with signals | builtin | | 0.95 | | | |
| ui.modal | Angular CDK Dialog | builtin | | 0.95 | | | |
| ui.date-picker | `@angular/material` datepicker | package | `@angular/material` | 0.8 | 1.0 | 0.4 | |
| ui.select | Native select + CDK listbox | builtin | | 0.85 | | | |
| routing.client | Angular Router (guards, lazy `loadComponent`) | builtin | | 1.0 | | | |
| state.local | `signal()` / `computed()` for `local!` and `ri!` variables | builtin | | 0.95 | | | |
| data.http | `HttpClient` against the upstream `appian-spring` OpenAPI client | builtin | | 0.95 | | | |
| security.groups | Route guards from Azure AD group claims (must match the Java role mapping) | builtin | | 0.9 | | | always |
| bpm.human-task | Task inbox calling the Java task API | builtin | | 0.9 | | | |

The OpenAPI client generator is a decision too (capability `api.client-generator`, not in the factory catalog): propose
options (for example a typescript-angular generator or a codegen that emits `HttpClient` services), verify each exists, and
let a person choose.
