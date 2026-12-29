# Capability catalog: React side to Angular

Options per capability. `kind`: builtin (framework), custom (we write it), package. `fit` is convention_fit,
`compat` compatibility, `foot` footprint (all 0 to 1 judgements for the default Angular profile; builtin and
custom omit what the rubric fixes). Registry facts (licence, downloads, publish date, advisories) are looked up live
by `stages/05-decide.md`; this catalog carries no facts. `review: always` sends the capability to the decisions gate.

| Capability | Option | kind | package | fit | compat | foot | review |
|---|---|---|---|---|---|---|---|
| ui.date-picker | Angular CDK + Tailwind calendar | custom | | 0.85 | | 0.95 | |
| ui.date-picker | Angular Material datepicker | package | `@angular/material` | 0.5 | 1.0 | 0.4 | |
| ui.date-picker | ngx-daterangepicker-material | package | `ngx-daterangepicker-material` | 0.6 | 0.6 | 0.7 | |
| ui.select | Native select + CDK listbox | builtin | | 0.85 | | | |
| ui.select | ng-select | package | `@ng-select/ng-select` | 0.8 | 0.95 | 0.7 | |
| ui.modal | Angular CDK Dialog | builtin | | 0.95 | | | |
| ui.modal | Own modal component | custom | | 0.6 | | | |
| ui.toast | Toast service + component | custom | | 0.8 | | | |
| ui.toast | ngx-toastr | package | `ngx-toastr` | 0.75 | 0.95 | 0.8 | |
| ui.charts | ng2-charts (Chart.js) | package | `ng2-charts` | 0.8 | 0.95 | 0.6 | |
| ui.charts | ngx-echarts | package | `ngx-echarts` | 0.7 | 0.9 | 0.4 | |
| ui.icons | lucide-angular | package | `lucide-angular` | 0.85 | 0.95 | 0.85 | |
| ui.icons | Inline SVG icon component | custom | | 0.75 | | | |
| ui.component-library | Rebuild components with Tailwind | custom | | 0.9 | | 0.95 | |
| ui.component-library | Angular Material | package | `@angular/material` | 0.4 | 1.0 | 0.4 | |
| routing.client | Angular Router (guards, lazy loadComponent) | builtin | | 1.0 | | | |
| state.global-store | Injectable service with signals | builtin | | 0.9 | | | |
| state.global-store | NgRx Signal Store | package | `@ngrx/signals` | 0.85 | 1.0 | 0.8 | |
| state.atoms | Signals (signal/computed) | builtin | | 0.95 | | | |
| http.client | Angular HttpClient + interceptors | builtin | | 1.0 | | | |
| http.data-fetching-cache | HttpClient + signals / resource() | builtin | | 0.85 | | | |
| http.data-fetching-cache | TanStack Query for Angular | package | `@tanstack/angular-query-experimental` | 0.75 | 0.85 | 0.8 | |
| forms.management | Reactive Forms (typed) | builtin | | 1.0 | | | |
| forms.management | Template-driven forms | builtin | | 0.6 | | | |
| validation.schema | Angular validators | builtin | | 0.85 | | | |
| validation.schema | zod (kept) | package | `zod` | 0.7 | 1.0 | 0.85 | |
| util.dates | date-fns | package | `date-fns` | 0.85 | 1.0 | 0.85 | |
| util.dates | Intl + Angular DatePipe | builtin | | 0.8 | | | |
| util.general | Native JS / TS utilities | builtin | | 0.85 | | | |
| util.general | lodash-es | package | `lodash-es` | 0.6 | 1.0 | 0.6 | |
| util.classnames | `[class]` bindings | builtin | | 1.0 | | | |
| i18n | Angular i18n (`@angular/localize`) | builtin | | 0.85 | | | |
| i18n | Transloco | package | `@jsverse/transloco` | 0.8 | 0.95 | 0.8 | |
| styling.css-in-js | Tailwind utility classes (restyle) or original stylesheets (strict parity) | custom | | 0.95 | | | |
| cloud.aws.s3 | Azure Blob (`@azure/storage-blob`); reason: uploads go to Azure Blob | package | `@azure/storage-blob` | 0.85 | 0.8 | 0.6 | always |
| cloud.aws.textract | Call the converted Document Intelligence API via HttpClient | custom | | 0.8 | | 0.9 | always |
| cloud.aws.sqs | No direct queue from the browser; use the Spring API | custom | | 0.9 | | 1.0 | always |

Preferred by policy in the default profile: `ui.component-library` "Rebuild components with Tailwind",
`styling.css-in-js` "Tailwind utility classes". Under strict parity the original stylesheets are kept, and these two
decisions say so explicitly.

Unknown capability (`unknown:<package>`): propose options as described in `stages/05-decide.md`.
