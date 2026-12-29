# Mapping rules: Appian SAIL to Angular

Unit kinds: `interface`, `page`, `task-form`, `record-view`, `routing`. `when` uses `kinds` and `features`
(`form`, `grid`, `dialog`, `chart`, `local-vars`, `rule-calls`, `save-into`).

**Target.** Angular (the profile's major), standalone components (default; never write `standalone: true`), signals,
zoneless change detection, strict TypeScript (no `any`), Tailwind utility classes, inline templates with built-in control
flow. Angular 20+ naming: `export class ReviewForm` (no `Component` suffix), selector `app-<kebab-name>`. Call only
endpoints from the OpenAPI client generated from the upstream `appian-spring` slice.

## Rules

- **general** (always). Keep behaviour identical to the Appian interface: same labels, same required fields, same
  validation messages, same buttons and their actions. Write the full file. Do not invent API paths; use the typed client
  you are given.
- **interface** (`kinds: interface, page, task-form, record-view`). An Appian interface becomes a standalone Angular
  component with an inline `template`. List every component, directive and pipe the template uses in `imports`. Use
  `inject()` instead of constructor injection.
- **local-vars** (`features: local-vars`). `local!name` becomes `signal()` (or `input()` when it is a rule input shown as a
  field). `ri!name` becomes `input()` / `input.required()`. Updates through `a!save` become `.set()` / `.update()` on the
  matching signal.
- **form** (`features: form`). SAIL form layouts become Reactive Forms or signal-backed fields. Required fields and
  validations must match the Appian rules. Submit calls the Java endpoint that replaces the interface's save or process start.
- **grid** (`features: grid`). `a!gridField` and record grids become the chosen table component (Material, PrimeNG or
  Tailwind). Columns, sorting and paging come from the interface definition.
- **dialog** (`features: dialog`). SAIL dialogs become CDK Dialog (or the chosen library's dialog). Close and confirm actions
  keep the same side effects.
- **rule-calls** (`features: rule-calls`). `rule!Name` calls that load or compute data become service methods on the OpenAPI
  client or a thin facade over it. Do not re-implement Appian expression rules in the browser when a Java endpoint already
  exists.
- **save-into** (`features: save-into`). `saveInto` and `a!save` chains become signal updates and, when they start a process
  or write data, an HTTP call. Preserve order: local updates first, then the request.
- **security** (`kinds: routing, page`). Interface and site visibility by Appian group becomes Angular route `canActivate`
  guards that check the same Azure AD group claims the Java API uses.
- **task-form** (`kinds: task-form`). A process user-task form loads its payload from `GET /tasks/{id}`, renders the fields,
  and completes with `POST /tasks/{id}/complete` using the outcome buttons from the process model (approve, reject,
  escalate...). The task endpoints are those of the Java task API in the upstream OpenAPI.
