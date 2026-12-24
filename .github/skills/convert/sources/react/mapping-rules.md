# Mapping rules: React to Angular

The planner attaches rules by id; the converter reads their text. `when` uses unit facts from the inventory: `kinds`,
`hooks`, `imports`, `features`. A rule without `when` always applies. Decisions override library choices.

**Target.** Angular (the profile's major), standalone components (default; never write `standalone: true`), signals,
zoneless change detection, strict TypeScript (no `any`), Tailwind utility classes, inline templates with built-in
control flow (`@if`, `@for`, `@switch`). Angular 20+ naming: `export class ProductCard` (no `Component` suffix), selector
`app-<kebab-name>`.

## Concept map

| React | Angular |
|---|---|
| Function component | Standalone component |
| Props | `input()` / `input.required()` |
| Callback props | `output()` |
| `useState` | `signal()` |
| `useMemo` | `computed()` |
| `useEffect` | `effect()`, lifecycle hook or RxJS, chosen by what the effect does (sync to DOM, subscription, data loading) |
| `useRef` (DOM) | `viewChild()` / `ElementRef` |
| `useRef` (mutable value) | class field |
| Context | `@Injectable` service with signals |
| Custom hook | service or `inject()`-based function |
| Redux, Zustand, MobX | service-based store or NgRx Signal Store, as decided |
| React Router | Angular Router, `canActivate` guards, lazy `loadComponent` |
| fetch, axios | typed API service with `HttpClient` and interceptors |
| react-query, SWR | decision (TanStack Query for Angular, or `HttpClient` with signals or `resource()`) |
| react-hook-form, Formik | typed Reactive Forms and validators |
| `cond && <X/>`, ternary | `@if` / `@else` |
| `list.map(...)` | `@for (...; track ...)` |
| `children`, render props | `<ng-content>` / `ng-template` |
| Portals, modals | CDK Overlay or Dialog (decision) |
| Error boundary | `ErrorHandler` and a fallback component |
| `className`, CSS, CSS-in-JS, UI kit | strict parity: keep the original classes and stylesheets; restyle: Tailwind |
| `process.env`, `import.meta.env` | `environment.ts` files |

## Rules

- **general** (always). Keep behaviour identical to the source: same texts, same order of elements, same requests.
  Convert only the client application: never write server code (HTTP servers, database access); the backend is
  converted separately and is called over HTTP. Keep exported names where they make sense in Angular and import
  converted dependencies only from the import paths you are given. Answer with the full file. ESLint is strict and
  fails the build gate: wrap numbers and other non-strings in `String(...)` inside template literals
  (`restrict-template-expressions`).
- **app-root** (`features: app-root`). This file is the application entry and holds the root component. Export that
  component as a standalone class with no inputs: `main.ts` bootstraps it. Drop the mounting code (`ReactDOM.render`,
  `createRoot`, `Provider`); keep a store defined here as signals in the component or a service. Keep every request,
  its order and its error handling (inject `HttpClient`), and render the same child components with the same wiring.
- **component** (`kinds: component, page`). Function component becomes a standalone component class with an inline
  `template`. List every component, directive and pipe the template uses in `imports`. Use `inject()` instead of
  constructor injection.
- **props** (`kinds: component, page`). Props become `input()` / `input.required()`; callback props (`onX`) become
  `output()` named without the `on` prefix (`onAdd` becomes `add = output<string>()`), emitted with `.emit()`.
- **use-state** (`hooks: useState`). `useState` becomes `signal()`; setters become `.set()` / `.update()`.
- **use-memo** (`hooks: useMemo, useCallback`). `useMemo` becomes `computed()`; `useCallback` becomes a plain method.
- **use-effect** (`hooks: useEffect, useLayoutEffect`; `features: effects`). `effect()` when it syncs signals to the
  outside (for example `document.title`), a lifecycle hook or the constructor for one-off work, RxJS or `toSignal`
  for subscriptions and data loading.
- **use-ref** (`hooks: useRef`). On a DOM element: `viewChild()`; as a mutable value: a class field.
- **context** (`features: context`; `hooks: useContext`). React Context and provider become an
  `@Injectable({ providedIn: 'root' })` service holding the value in a signal; `useContext(X)` becomes
  `inject(XService)`. Provider-only components disappear (the service is the provider).
- **route-wrappers** (`features: route-wrappers`). Components that only guard a route (`RequireAuth` rendering children
  or `<Navigate>`) become a `CanActivateFn` exported from the same file, using `inject(Router).createUrlTree()` for
  redirects.
- **custom-hook** (`kinds: hook`). `@Injectable({ providedIn: 'root' })` service (or an `inject()`-based function when it
  only wraps other injections). Expose state as signals.
- **store** (`kinds: store`). An `@Injectable({ providedIn: 'root' })` store: private `signal` state, public readonly
  signals and `computed()` selectors, methods for the actions. Selectors like `useCart((s) => s.items)` become
  `inject(CartStore).items`.
- **http** (`kinds: api`; `imports: axios`). axios or fetch becomes an `@Injectable({ providedIn: 'root' })` service using
  `HttpClient` (`inject(HttpClient)`), methods returning typed `Observable`s. Keep the same URLs (relative `/api/...`).
  Export the request and response types.
- **router** (`imports: react-router-dom, react-router`). `<Link to>` becomes `routerLink` (import `RouterLink`),
  `useNavigate` becomes `inject(Router).navigate`, `useParams` becomes an `input()` bound from the route (component
  input binding is enabled) or `inject(ActivatedRoute)`.
- **routing** (`kinds: routing`). Route table becomes `export const routes: Routes = [...]` (file `app.routes.ts`) with
  lazy `loadComponent: () => import('...').then((m) => m.X)`. Guards from wrappers become `canActivate: [guardFn]`. The
  app shell (`<router-outlet />`) already exists.
- **conditionals** (`features: conditionals`). `cond && <X/>` and ternaries become `@if (...) { } @else { }`; early
  `return null` becomes an `@if` around the template.
- **lists** (`features: lists`). `list.map(...)` becomes `@for (item of list; track item.id) { }` (track a stable key).
- **children** (`features: children`). `children` becomes `<ng-content />`; render props become `ng-template` and
  `ngTemplateOutlet`.
- **forms** (`imports: react-hook-form, formik`). Typed Reactive Forms (`ReactiveFormsModule`, `FormBuilder.nonNullable`,
  `Validators`); `register('x', { required: true })` becomes `formControlName` plus `Validators.required`; error
  messages shown with `@if` on the control's state.
- **classnames** (`imports: clsx, classnames`). `[class]` / `[class.x]` bindings; plain CSS classes stay (strict
  parity) or become Tailwind utilities (restyle).
- **test-ids** (`features: test-ids`). Keep every `data-testid` attribute exactly as it is: the oracle selects by them.
- **styling** (`kinds: component, page`). Strict parity: keep the original elements, class names and texts, with the
  original stylesheets from `original-styles/`; no component CSS files and no CSS-in-JS. Restyle: Tailwind utility
  classes in the template, same visual structure.
- **env** (`features: env`). `process.env` and `import.meta.env` become values from `src/environments/environment.ts`.
