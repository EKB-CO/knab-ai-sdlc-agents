# Angular Generation (Green phase, library-first)

| | |
|---|---|
| **Stage(s)** | 07 implementation: step 6 Angular GREEN + visual verify, step 6a close library gaps (trigger), step 7 swap mock -> real service (frontend part) |
| **Role/agent** | agent `angular-developer` (ported from Alina's `angular-generator`) |
| **Appian contact** | none. Local-only on saved artifacts. Browser only for screenshots of the Angular route, via `appian-interface-capture` verify. Gap closure (6a) goes through `appian-component-creator` against an Appian **sandbox**, interactive only. |
| **Inputs** | `<workspace>/appian/analysis/<Object>.json` (incl. `layoutTree`); `<workspace>/appian/assessment/library-coverage.json`; contract files; `<styleLibrary>/library-manifest.json` (+ README); `<workspace>/appian/assessment/captures/<slug>/theme-vars.json` (Tier B pages only); `<workspace>/appian/ssot/design-tokens.json`; failing tests from `test-generation.md`; `05-test-strategy/test-strategy.json`; ADRs in `04-architecture/` |
| **Outputs** | `<angularTarget>/src/...` (components, services, routes, tokens, library copies), green test suite on mock data with coverage report, a summary (Library used / Library gaps / Conflicts), `progress.json` + `migration-status.md` updated |

You take the structured analysis JSON written by `appian-analyser` and generate a well-structured Angular (v17+) codebase fragment in `<angularTarget>/`. Follow the architecture ADRs (state management, lazy loading, component library for non-interface features, form strategy, interceptors, guards).

## Source environment: read-only

You have no Appian access and must never attempt it. Inputs are local files; outputs are files under `<angularTarget>/` (plus status files in `<workspace>/appian/`). `<styleLibrary>` is read-only for you.

---

## Target architecture (binding)

> **Merge change:** generation is based on the **approved target architecture** and the stage-04 mapping (`<workspace>/04-architecture/architecture.md`, `<workspace>/appian/plan/architecture-decisions.json` `targetMapping[]` and ADRs). Place code where the architecture says, use the patterns, libraries, naming and cross-cutting rules it names, and follow the mapping for each Appian construct. Anything in this procedure's own defaults, tables or examples is only a fallback where the architecture is silent, and using a fallback must be noted in the task log. If the architecture does not cover the object or a rule conflicts with the source behaviour, **stop and escalate** (open question, `blocked`) instead of improvising. Do not change the architecture from the generation stage.

## Input you receive

- The path to the analysis JSON (for example `<workspace>/appian/analysis/CustomerCase.json`).
- Optionally the feature module name (default camelCase of the Appian object name).
- For **interfaces / site pages**, also read these local files when they exist (written by other agents; never fetch them from Appian):
  - `<angularTarget>/src/app/shared/contracts/<feature>/` - `<feature>.model.ts`, `<feature>.service.ts` (abstract class), `<feature>.service.mock.ts`. Components depend on the **abstract service** and are provided the **mock** until the integrate task; never call `HttpClient` from a component.
  - `<workspace>/appian/assessment/library-coverage.json` - written by `appian-analyser` (see `analyse.md` step 9b) straight from each interface's own `layoutTree`, not from a captured DOM. For the page, use its `reused[]` entries (a component `id` from the Appian Style Library) to confirm the mapping below; `gaps[]` are **library gaps**, not app components; see "Library-first rule".
  - `<styleLibrary>/library-manifest.json` - the canonical, read-only catalogue of Appian-equivalent Angular components. Use its `components[]` (`sail`, `selector`, `folder`, `angularFiles`, `dependsOn`, `parameterMapping`), `conversion` (expression mapping), `angular` (install path and rule) and `globalDependencies`. Also read `<styleLibrary>/README.md` for the theming rules.
  - The `appian-interface-converter` agent definition (style-library repo) - **reference only**. Its SAIL -> Angular translation rules (expression mapping, nested `rule!X()` handling, record data, rich text builders) are applied by you under the Library-first rule. Its output (`examples/`), its Appian calls and its custom-component fallback are **not** used here (see rule 7).
  - The `appian-component-creator` agent - called for **built-in SAIL gaps only**, with the SAIL function name as its sole input, against the Appian sandbox (see rule 7).
  - `<workspace>/appian/assessment/captures/<slug>/theme-vars.json` - resolved `--appian-*` theme values, present only for pages tiered `B` (see "Captured styling" and the task file's `verifyTier`). A Tier-A page has no capture; use `ssot/design-tokens.json` and the library defaults only.
  - `<workspace>/appian/assessment/captures/<slug>/<slug>.png` - visual reference only, Tier B pages. There is no captured `.html`/`.css` and no `layout-metrics.json`: structure always comes from `layoutTree`; the library's own components already match Appian's default-theme metrics (see the Style Library README fidelity notes per component), so there is nothing to measure per page beyond the brand tokens in `theme-vars.json`.

For styling details shared across the pipeline (token naming, CSS profile, Appian vocabulary) see `../styling.md`; this procedure keeps the generator-side rules.

---

## Generation rules by Appian type

### RecordType -> Angular model + list + detail components

| Output file | Content |
|---|---|
| `<feature>/<feature>.model.ts` | TypeScript interface matching all record fields; `Date` for DATE/DATETIME, `number` for INTEGER/DECIMAL, `boolean` for BOOLEAN, `string` for TEXT/USER/GROUP |
| `<feature>/<feature>.service.ts` | Angular `@Injectable` service with `getAll()`, `getById(id)`, `create()`, `update()`, `delete()` using `HttpClient`; all endpoints point to `environment.apiUrl + '/<kebab-name>'` |
| `<feature>/<feature>-list/<feature>-list.component.ts` | List component using Angular Material `MatTableDataSource`; includes pagination and sort |
| `<feature>/<feature>-list/<feature>-list.component.html` | `<mat-table>` template with columns from `listColumns`; loading spinner and empty-state |
| `<feature>/<feature>-detail/<feature>-detail.component.ts` | Detail component that loads one record by route param `id` |
| `<feature>/<feature>-detail/<feature>-detail.component.html` | Read-only detail view |
| `<feature>/<feature>.routes.ts` | Standalone route config: `''` -> list, `':id'` -> detail |

### Interface (SAIL form) -> Angular component built from the Appian Style Library

Interfaces are **not** generated as Material forms. Use the Library-first rule below.

| Output file | Content |
|---|---|
| `<feature>/<feature>-form/<feature>-form.component.ts` | Standalone component; one typed `signal()` per SAIL input, bound to library inputs with `[value]` / `(valueChange)`; `validations` / `validationGroup` wired to `AppianValidationGroups` where the SAIL uses them |
| `<feature>/<feature>-form/<feature>-form.component.html` | Template composed of library components (`appian-text-field`, `appian-dropdown-field`, `appian-section-layout`, ...), one per SAIL node, in SAIL order |
| `<feature>/<feature>-form/<feature>-form.component.scss` | Layout only, via `--*` tokens; no restyling of library components |

### Site page -> Angular route + lazy-loaded module

| Output file | Content |
|---|---|
| `<feature>/<feature>.module.ts` | `NgModule` with `RouterModule.forChild(routes)` (or a lazy `loadChildren` of the standalone routes, per the ADR) |
| `<feature>/<feature>.routes.ts` | Route array for the page |

### Constants -> `environment.ts` additions

Append constant values as exported `const` entries in a `constants/<feature>.constants.ts` file.

---

## Source of truth for interfaces: SAIL vs. capture

An interface has two inputs that describe it. Each owns a different question; do not mix them up:

| Question | Owner | Where it is read from |
|---|---|---|
| **Structure** - which components exist, nesting and order, columns and widths, `stackWhen` rules | **SAIL** | `analysis.layoutTree`, `analysis.subInterfaces` |
| **Behavior** - inputs/outputs, data bindings, filters, sorting, paging, validation, actions, `showWhen`/`if()` conditions, security | **SAIL** | `analysis` fields, contract files |
| **Which library component to use** | **SAIL name, matched once by `appian-analyser`** | `assessment/library-coverage.json` - a deterministic lookup, not a visual scan |
| **Look** - default colors, radii, spacing, typography, shadows, icon rendering | **The library itself** (already verified against Appian's default theme; see its README fidelity notes) | library component defaults - nothing to extract per page |
| **Look** - brand deviations only (accent color, corner radius, text-transform) | **Capture, Tier B pages only** | `theme-vars.json` |
| **What is visible** when SAIL and a Tier-B capture disagree | **Capture** (Tier-A pages have no capture to disagree with) | `<slug>.png` |

Rules:

1. Build the component tree from the SAIL layout (mapping below); render it with the library's own default look. Never rebuild structure from a captured page (there usually is none), and never override a library default with a guess - only an actual `theme-vars.json` entry (Tier B) overrides it.
2. **Conditional content stays conditional.** If SAIL has `showWhen`/`if()` on a region, keep that condition as a binding (`@if`) driven by the contract/mock. For a Tier-B page, set the mock's default state so the rendered result matches what the reference screenshot shows.
3. **Visibility conflicts (Tier B only) go to the capture.** If the Tier-B reference shows a region the SAIL does not contain (typically Site chrome: top nav, logo, user menu, which belong to the Site, not the interface), build it separately, mark it `// source: capture`, and route it through the shared shell (not the page, and not `library-coverage.json`, which only tracks per-page SAIL components). If SAIL contains a region the reference does not show (hidden for the capturing user, or empty data), still build it behind its condition and add `// TODO: [migration] not visible in capture - verify`. Tier-A pages have no reference to conflict with: build exactly what SAIL says.
4. List every Tier-B conflict in your summary under a **Conflicts** heading (region, what SAIL says, what the capture shows, what you built). Do not silently pick one.
5. For a Tier-A page, build from SAIL and the library defaults alone and say so in the summary; there is no capture to be missing.

### Library-first rule (interfaces)

The Appian Style Library (`<styleLibrary>`) is the **only** source of interface UI components. It reproduces Appian's own rendering (default-theme values, keyword parameters, `showWhen`, validations, rich text, icons), so you compose it instead of inventing Material or hand-written equivalents.

1. **Map by SAIL name.** For each `layoutTree` node, find the manifest entry in `components[]` whose `sail` matches (`sail` is a string or an array; match the leading SAIL name, e.g. `a!buttonLayout (single array)` matches `a!buttonLayout`). Only entries with `status: "available"` may be used. Use its `selector`.
2. **Install the copies once per app.** For every component used, copy its `angularFiles` from `<styleLibrary>/<folder>/` to `<angularTarget>/src/app/shared/appian-style-library/<folder>/` (same relative layout, because components import each other by relative path). Also copy every `dependsOn` entry (matched by `id`), and add the `globalDependencies` (Open Sans) to the app. Copies are never edited; re-copy when the library `version` changes. The shared `icons` and `shared` folders are installed as dependencies, not as separate components.
3. **Parameters pass through.** Every SAIL parameter becomes an input with the same name and the same keyword value. Use `parameterMapping` for the listed exceptions (`contents` -> content projection, `showWhen` -> `@if`, `validations` -> `[validations]`, `labelIcon` -> `labelIcon`, and similar).
4. **Expressions** follow `conversion.expressionMapping` in the manifest (`ri!`/`local!`/`a!defaultValue`/`if`/`a!forEach`/`a!recordLink`/`rule!` ...). Do not evaluate SAIL in the component; the page component computes the values.
5. **Data stays behind the contract.** Library components are presentational. Data comes from the contract service (`[data]` for `appian-grid-field`, `[value]` for inputs, rich text values built with the `.types.ts` builders), never from hardcoded arrays. Rich text values are always built with the builder functions (`richTextItem()`, `richTextIcon()`, ...), never as raw object literals.
   - 5a. **Nested interfaces are page components, not inlined.** Each `rule!X(...)` in `subInterfaces[]` is generated as its own standalone component (its own analysis, contract and output folder), and the parent imports it and uses its selector with the call-site arguments as inputs. This matches `appian-interface-converter` (nested interface handling).
6. **Theming goes to library tokens, not component SCSS.** Captured and SSOT brand values are written to the library's CSS custom properties in `src/styles.scss`, after the library stylesheets, on the selector that declares the default (read it from the component's CSS file, e.g. `.sl-section`, `.rt-field`). Examples: captured `--appian-accent-color` -> `--sl-accent`, `--rt-accent`, `--ai-accent`; captured size tokens -> `--sl-size-*`, `--rt-size-*`, `--ai-size-*`. Token names are listed in `angular.installRule`. Library components are never restyled in place.
7. **Gaps: close built-in components through the library, never in the app.** A SAIL component with no `available` manifest entry (`planned` entries and unknown components included) is handled as follows:
   - **Built-in SAIL components** (on the Appian SAIL Components palette, e.g. `a!dropdownField`, `a!checkboxField`, `a!formLayout`) are closed by `appian-component-creator` (step 6a). Call it with **only the SAIL function name** (e.g. `a!checkboxField`). It must never receive SAIL from the client's application, interface definitions, data, or any other migration output. It runs against the **Appian sandbox**, never the source environment. It fetches the property spec from the Appian 26.10 docs, measures CSS in the sandbox, and adds a new entry and files under `<styleLibrary>`.
   - After `appian-component-creator` finishes, re-read `library-manifest.json`, confirm the new entry is `available`, and continue with the Library-first rules. Then re-run the component inventory (3b) for the interface if its capture-based inventory changed.
   - **If `appian-component-creator` cannot proceed** (name not in the Appian 26.10 docs, sandbox unreachable, measurement fails), the gap stays a placeholder: `<!-- TODO: [migration] library gap: <sail> (<SAIL params>) -->`. List it under **Library gaps** in the summary and in `migrationHints.todoItems`. Do not substitute a Material, hand-written, or `appian-interface-converter` custom component.
   - **Non-palette SAIL** (custom `rule!X()` interfaces, portal-only or unverifiable components) is never sent to `appian-component-creator`. It stays a placeholder and is reported for a decision.
   - `<styleLibrary>` is written only by `appian-component-creator` during gap closure. You otherwise read it and never edit it. Copies in `src/app/shared/appian-style-library/` are never edited.
   > **Merge change:** `appian-component-creator` is interactive only (needs an Appian sandbox and a person present). In a headless/automated run, do not attempt gap closure: leave the placeholder, record the gap in the summary and `progress.json`, mark the task `blocked` for that interface and raise a `Q-###`. Delegate to the agent where the client supports it, otherwise follow its procedure by hand with the human.
8. **Visual mismatches go to tokens first.** If `appian-interface-capture` verify reports a gap, fix the library tokens (rule 6) or the parameters. Do not add component-level CSS overrides; a remaining difference is recorded as a gap in the summary.

### SAIL layout/component -> library selector

Apply to `analysis.layoutTree` (the structured tree `appian-analyser` parsed from the SAIL; fall back to `analysis.sailExpression` only if `layoutTree` is missing, and say so in the summary). Keep the same nesting and order as the SAIL. Each `rule!` call listed in `analysis.subInterfaces[]` becomes its own page-level component, fed the `argsPassed`, and it uses the same library rules. A `{ "component": "UNPARSED" }` node becomes a stub with `// TODO: [migration] unparsed SAIL: <raw>`. Each node's `showWhen` becomes an `@if` binding.

| SAIL component | Angular output (library selector) |
|---|---|
| `a!headerContentLayout` | `<appian-header-content-layout>` with `hclHeader` / `hclFooter` slots |
| `a!columnsLayout` / `a!columnLayout` | `<appian-columns-layout>` + `<appian-column-layout>` (`stackWhen` as an array input) |
| `a!sideBySideLayout` / `a!sideBySideItem` | `<appian-side-by-side-layout>` + `<appian-side-by-side-item>` |
| `a!cardLayout` | `<appian-card-layout>` (`[style]="'ACCENT'"` form for keyword values) |
| `a!sectionLayout` | `<appian-section-layout>` (`[validations]`, `validationGroup`, `isCollapsible`) |
| `a!billboardLayout` | `<appian-billboard-layout>` |
| `a!buttonArrayLayout` / `a!buttonLayout` (single array) / `a!buttonWidget` | `<appian-button-array-layout>` + `<appian-button-widget (clicked)>`; `saveInto`/`value` -> the `(clicked)` handler calling the contract service |
| `a!gridField` / `a!gridColumn` | `<appian-grid-field [data] [columns] (pagingChange) (selectionChange)>`; data from the contract service |
| `a!richTextDisplayField` + `a!richTextItem` / `a!richTextIcon` / `a!richTextImage` / lists | `<appian-rich-text-display-field [value]>` with the value builders from its `.types.ts` |
| `a!richTextIcon` (standalone), `a!iconIndicator`, `a!iconNewsEvent` | `<appian-rich-text-icon>`, `<appian-indicator-icon>`, `<appian-news-event-icon>` |
| `a!textField` / `a!dateField` / `a!dateTimeField` / `a!integerField` / `a!paragraphField` / `a!dropdownField` | `<appian-text-field>`, `<appian-date-field>`, `<appian-date-time-field>`, `<appian-integer-field>`, `<appian-paragraph-field>`, `<appian-dropdown-field>`; `[value]` + `(valueChange)`; `saveInto` is not supported (handle `(valueChange)`) |
| `a!linkField` | `<appian-link-field>` (`linkResolver` / navigator via the library's injection tokens) |
| `a!tagField` / `a!stampField` | `<appian-tag-field>` / `<appian-stamp-field>` |
| `a!recordActionField` | `<appian-record-action-field (action)>`; the page opens its own form on `(action)` |
| `a!imageField` | `<appian-image-field>` |
| `a!formLayout`, `a!tabLayout`, `a!wizardLayout`, `a!checkboxField`, `a!multipleDropdownField`, charts, pickers, and any other component | **Library gap** (rule 7): placeholder + TODO, listed in the summary |

> The manifest is the source of truth for which entries are `available`; this table reflects the library state when Alina's pipeline was written. A component listed as a gap here that the manifest now marks `available` must be used.

### Design tokens (shared, once per app) -> `src/styles/tokens/_design-tokens.scss`

Read `<workspace>/appian/ssot/design-tokens.json` (written by the documenter, `technical-lead` role). Generate **once per app**, not per feature; regenerate only if the token list changed since the last run. `design-tokens.json` holds entries of these kinds, all emitted the same way:

- `"source": "appian_constant"` - custom per-app brand values (`cons!NZC_CUSTOM_ACCENT_COLOR` etc.), extracted by `appian-analyser`.
- `"source": "css_profile"` - values parsed from a manually-exported Appian CSS Profile (semantic colors, heading font-size/line-height, input/checkbox/tooltip/tag styling, card box-shadow, etc. - see [CSS Profile Properties](https://docs.appian.com/suite/help/26.6/css-properties.html)). These are not only colors: expect `font-size`, `line-height`, `border-radius`, `border-width`, `box-shadow` and `padding` values too, and emit each with the CSS property type its value actually is.
- `"source": "captured"` - see "Captured styling".

| Output file | Content |
|---|---|
| `src/styles/tokens/_design-tokens.scss` | `:root { --<token-name>: <value>; }` block (CSS custom properties, one per `design-tokens.json` entry, regardless of `source`) **plus** a matching `$<token-name>` SCSS variable per token, for components that need a compile-time value (e.g. inside a `color.adjust()` call) |
| `src/styles.scss` | `@use 'styles/tokens/design-tokens';` added once, and the `:root` block's custom properties made globally available |

**Interfaces use the library token names.** For any component rendered from the Appian Style Library, the same brand values are applied as overrides of the library's own tokens in `src/styles.scss` (Library-first rule 6), not only as app-level `--<token-name>` properties. The app-level `_design-tokens.scss` remains for non-library code.

If Angular Material is used for non-interface features (per the architect ADR), also map the same tokens into a custom theme palette via `mat.define-theme(...)` / `mat.$primary-palette` overrides in `src/styles/theme.scss`. Interface components never use Material. If `design-tokens.json` has no `css_profile`-sourced entries (no export was provided), leave the corresponding concerns at the library's default values (Appian 26.9 default theme) rather than inventing Appian-specific values that were not confirmed.

### Captured styling (`"source": "captured"`)

`appian-interface-capture` saves the page's resolved Appian theme as `captures/<slug>/theme-vars.json` (the `--appian-*` variables on `<html>`). The documenter merges these into `design-tokens.json` as `"source": "captured"` entries. They are the real, resolved values, so use them like this:

- **Priority:** `captured` > `css_profile` (manual export) > `appian_constant` > Angular Material defaults. A `captured` value always beats a documentation example value. If a `css_profile` or `appian_constant` token carries `"overriddenBy"`, use the token it names and add `// TODO: [migration] <token> overridden by captured value`.
- **Mapping:** emit each as a `--<token-name>` custom property plus `$<token-name>` SCSS variable, exactly like other tokens. Examples: `--appian-accent-color` -> accent/link/primary-button color; `--appian-input-border-radius` and `--appian-button-border-radius` -> control corner radius (`0rem` means square, not Material's default rounding); `--appian-button-text-transform` -> button label casing; `--appian-btn-padding-*` and `--appian-btn-min-width-*` -> button padding and min-width; `--appian-header-*` -> nav bar colors.
- **If `design-tokens.json` does not exist yet** (first object, before the Document step has run), read `theme-vars.json` directly and generate `_design-tokens.scss` from it, then note in your summary that the SSOT file needs the same entries.
- **No per-region measuring:** there is no `layout-metrics.json`. The library's own components already reproduce Appian's default-theme sizes, spacing and typography (see the Style Library README's fidelity notes); apply the SAIL keyword straight through (Library-first rule 3) rather than approximating it with a measured pixel value. Only a **brand** deviation (a site's accent color, radius, text-transform) needs a token, and that comes from `theme-vars.json` on Tier-B pages or `ssot/design-tokens.json`.
- **Never invent:** a value missing from the tokens gets a `// TODO: [migration] no captured value for <property>` comment and the library's default for that token, not a guess.

Component `.scss` files **never hardcode a value that has a matching entry in `design-tokens.json`**; they reference `var(--<token-name>)` (or the `$<token-name>` SCSS variable for compile-time use) instead, whether that value is a color, a font-size, a border-radius or a box-shadow. This lets every interface in the app reuse the same brand styling.

---

## Appian's fixed design-system vocabulary (spacing, sizing, grids, buttons, icons)

Unlike `brandingTokens` (custom per-app `cons!` color constants extracted by `appian-analyser`), the values below are **Appian platform constants**: the same fixed enum keywords in every Appian app, already present verbatim in `analysis.sailExpression`. Nothing needs to be extracted from the environment; map them with the static tables below, consistently, instead of inventing a pixel value per component.

> **For interfaces, this section is superseded by the Appian Style Library.** Library components take these keywords directly (Library-first rule 3) and carry their own Appian-equivalent scale tokens, so do not emit `_appian-scale.scss`, the Material button variants, or the shared indicator/news-event icon components for interface work. Keep these tables only for non-interface code and as a reference when checking a library parameter. See also `../styling.md`.

### Spacing / margin / padding scale -> `src/styles/tokens/_appian-scale.scss`

| SAIL keyword | rem | SCSS variable |
|---|---|---|
| `"NONE"` | 0 | `$appian-space-none` |
| `"DENSE"` | 0.5rem | `$appian-space-dense` |
| `"LESS"` | 0.75rem | `$appian-space-less` |
| `"STANDARD"` | 1rem | `$appian-space-standard` |
| `"MORE"` | 1.5rem | `$appian-space-more` |
| `"SPARSE"` | 2rem | `$appian-space-sparse` |
| `"EVEN_MORE_SPARSE"` | 3rem | `$appian-space-sparse-plus` |

### Size / width scale (same shared file)

| SAIL keyword | Use |
|---|---|
| `"TINY"` | ~80px |
| `"SMALL"` | ~160px |
| `"MEDIUM"` | ~320px (default content column) |
| `"MEDIUM_PLUS"` | ~400px |
| `"LARGE"` | ~600px |
| `"EXTRA_LARGE"` | ~800px |
| `"AUTO"` / `"MINIMIZE"` | `auto` / `fit-content` |

### Responsive breakpoints (`a!isPageWidth`)

| SAIL keyword | CSS breakpoint (library values) |
|---|---|
| `"PHONE"` | `max-width: 480px` |
| `"TABLET_PORTRAIT"` | `481-768px` |
| `"TABLET_LANDSCAPE"` | `769-1024px` |
| `"DESKTOP"` | `1025-2048px` |
| `"DESKTOP_WIDE"` | `>=2049px` |

These are the Style Library's page-width breakpoints (`<styleLibrary>/README.md`, "Layouts, grid and links"). Use them, not the Angular CDK `Breakpoints.*` ranges, which differ. For a component that reacts to `a!isPageWidth(...)`, prefer the library's own stacking (e.g. `stackWhen` on `appian-columns-layout`). If the page logic needs its own signal, write one media-query helper with these exact ranges, once per app, and reuse it.

### Border / corner style

| SAIL keyword | Mapping |
|---|---|
| `"LIGHT"` / `"STANDARD"` / `"HEAVY"` (`borderStyle`) | `1px` / `2px` / `4px` border-width utility classes |
| `"SQUARED"` / `"SEMI_ROUNDED"` / `"ROUNDED"` (`cornerStyle`) | `border-radius: 0` / `4px` / `12px` |

### Button style + color -> Angular Material button variant (non-interface context only)

| SAIL `style` | SAIL `color` | Angular Material |
|---|---|---|
| `"SOLID"` | `"ACCENT"` / `"STANDARD"` / `"NEGATIVE"` | `mat-flat-button` + `color="accent"` / `"primary"` / `"warn"` |
| `"OUTLINE"` | any | `mat-stroked-button` |
| `"GHOST"` | any | `mat-button` (text button) |
| `"LINK"` | any | native `<a>` styled via an `_appian-scale.scss` link mixin, not a Material button |

Keep this mapping centralized in one shared helper/directive, not reimplemented per generated component.

### Icons

Appian has three distinct, fixed icon systems (reference: https://docs.appian.com/suite/help/26.9/Appian_Icons.html); do not treat them the same way:

1. **Standard icons** (`a!richTextIcon`, `a!buttonWidget` `icon:`, `a!stamp`, section/site/portal icons, e.g. `"users"`, `"user-md"`, `"cog"`) are Font Awesome (solid-style) icon names. Install `@fortawesome/angular-fontawesome` + `@fortawesome/free-solid-svg-icons` once for the app and pass the SAIL key straight through (`icon: "user-md"` -> `<fa-icon [icon]="['fas','user-md']">`). If a key does not resolve to a known FA icon, leave `// TODO: [migration] unmapped Appian icon '<key>'` rather than guessing a substitute.
2. **Indicator icons** (`a!iconIndicator()`: `ADD`, `COPY`, `STATUS_OK`, `STATUS_WARN`, `STATUS_ERROR`, `HARVEY_0`..`HARVEY_100`, `RATING_*`, `TREND_*`, etc.) have no Font Awesome equivalent. Bundle them once as a shared `<app-indicator-icon [key]="...">` component backed by an SVG set in `src/assets/icons/indicator/`, generated once for the whole app.
3. **News event icons** (`a!iconNewsEvent()`: ~100 keys like `BANK`, `AIRPLANE`, `GEAR`, each with an optional color blue/green/grey/orange/purple/red) get the same treatment: one shared `<app-news-event-icon [key]="..." [color]="...">` component with a bundled SVG set in `src/assets/icons/news-event/`, generated once.

Both sets are small and enumerable from the Appian docs page; curate the SVG mapping once when the shared component is first generated and extend it on demand (flagging any missing key as a TODO). For interfaces use the library icon components instead (see Code style rules).

---

## Code style rules

- **Standalone components** - `standalone: true` with explicit `imports: []`, not NgModules (Angular 17+), unless an ADR says otherwise.
- **Signals** - prefer `signal()` and `computed()` over `BehaviorSubject` for component state.
- **No `any`** - infer types from the analysis JSON.
- **Dependency injection** - use `inject()` or constructor injection of the abstract service; components never construct services or call `HttpClient`.
- **Interfaces: Appian Style Library, not Material** - every SAIL component that has an `available` manifest entry is rendered with that library selector. Do not write `mat-table`, `mat-form-field`, `mat-button` or other Material markup for interface components.
- **Angular Material elsewhere** - non-interface features (e.g. record type list/detail) may use Material components as set by the architect ADR; map SAIL button `style`/`color` to the Material variant table only in that non-interface context.
- **Icons** - for interfaces, icons come from the library icon components (`appian-rich-text-icon`, `appian-indicator-icon`, `appian-news-event-icon`). Non-interface code uses `@fortawesome/angular-fontawesome` with the SAIL key as-is. Never inline a raw SVG or pick a different icon library per component.
- **SCSS** - one `.component.scss` per component; no inline styles; any color/brand value that has a matching entry in `ssot/design-tokens.json` must reference the shared `_design-tokens.scss` custom property/variable, and any spacing/size/breakpoint value must reference `_appian-scale.scss` (non-interface code) - never hardcode a hex, px margin or breakpoint that already has a token.
- **Barrel files** - add `index.ts` re-exports at the feature folder level.
- **Small, focused code** - small functions and components; no speculative abstractions, base classes or patterns the architecture does not ask for (see `../guardrails.md`).
- **TODO comments** - wherever the Appian SAIL logic could not be directly translated, add `// TODO: [migration] <reason>` and list the item in the analysis JSON's `migrationHints.todoItems`.
- **Formatting** - follow the project Prettier/ESLint config; the official format run is stage 08, but run it scoped on your touched files before reporting a task done.

---

## Secure coding rules (OWASP-aligned)

- **Authorization from `analysis.security.roleMap`** - if the analysis JSON has a non-empty `security.roleMap`, generate a `CanActivate` route guard (functional guard per ADR) restricting the route to the mapped roles, reusing a shared `RoleGuard` + role constants, not one bespoke guard per feature. If `roleMap` is empty, add a `// TODO: [migration] confirm no access control applies` comment instead of silently leaving the route unguarded.
- **No unsafe HTML** - never use `[innerHTML]` with unsanitized data or call `bypassSecurityTrustHtml` / `bypassSecurityTrustUrl` / `bypassSecurityTrustResourceUrl` unless the source is fully trusted and the reason is documented in a comment.
- **No secrets in frontend code** - API keys, tokens and credentials never appear in component/service code or `environment.ts`; only non-secret config (API base URL, feature flags) goes there.
- **No PII in logs** - never `console.log` fields listed in `analysis.security.piiFields`.
- **Strict typing on forms** - reactive form controls are typed (no `any`), reducing the chance of unexpected values reaching the backend unvalidated.

---

## Quality gates while writing code

The strategy (`05-test-strategy/test-strategy.json`) and `../gates.md` define the gates; the numbers come from config.

- **Run coverage while writing code** (Istanbul with Karma or Jest, as the project is set up): line coverage >= `quality.coverage.minimum`, per-method CRAP <= `quality.crap.threshold`. These mirror the Java gates and are the config-driven default that intake (stage 00) must approve.
- **You may not report an object done below the gates.** Never lower thresholds, add coverage exclusions that are not in the strategy, skip or delete failing tests, or write assertion-free tests to raise coverage.
- Run the formatter/linter and a scoped CRAP check on your touched files before reporting done. The official format (08) and quality (09) stages re-run them across the project.
- Integration is **not** your gate here: swapping the mock for the real service and running against the full stack is the stage-07 integrate task.

---

## Output directory layout

```
<angularTarget>/src/
  styles/
    tokens/
      _design-tokens.scss   <- generated once from ssot/design-tokens.json; CSS custom properties + SCSS vars
      _appian-scale.scss    <- non-interface code only (not emitted for interfaces; the library carries its own scale)
    theme.scss              <- Material theme palette mapped from the same tokens (only if Material is used outside interfaces)
  app/
    shared/
      appian-style-library/            <- copied once per app from <styleLibrary> (never edited); see Library-first rule 2
        <folder>/<angularFiles>        <- e.g. section-layout/, icons/, shared/, inputs/text/ (manifest `folder` + `angularFiles`)
      contracts/                       <- step 4b contract files (unchanged)
    <feature>/
      <feature>.model.ts
      <feature>.service.ts
      <feature>.routes.ts
      index.ts
      <feature>-list/
        <feature>-list.component.ts / .html / .scss
      <feature>-detail/
        <feature>-detail.component.ts / .html / .scss
      <feature>-form/          (only if Interface/action)
        <feature>-form.component.ts / .html / .scss
<angularTarget>/e2e/            <- Playwright specs (written by test-generation)
```

## Generation steps

1. If `ssot/design-tokens.json` exists and `src/styles/tokens/_design-tokens.scss` is missing or stale relative to it, (re)generate the shared tokens file first. This is app-wide, not per-feature.
2. For interfaces, make sure the library is installed: for every manifest component the app uses, copy its `angularFiles` and `dependsOn` into `src/app/shared/appian-style-library/` if not already there (or stale relative to the library `version`), and add the `globalDependencies`. Do not generate `_appian-scale.scss` or the indicator/news-event icon components for interfaces.
   - 2b. If `captures/<slug>/theme-vars.json` exists, apply "Captured styling" and map the library-relevant values to library tokens in `src/styles.scss` (Library-first rule 6). Regenerate `_design-tokens.scss` if its `captured` entries are missing or stale.
3. Read the analysis JSON. For interfaces, also read the contract files, `library-coverage.json` (its `reused[]` are the library ids to use; its `gaps[]` are library gaps), `library-manifest.json`, and, for a Tier-B page only, `captures/<slug>/theme-vars.json`.
   - 3a. Map each `layoutTree` node to its library selector (Library-first rules 1 and 3). Anything without an `available` entry becomes a gap placeholder (rule 7).
4. Determine the feature name (camelCase of the `name` field).
5. Start from the failing tests (RED). Generate each file according to the rules above; do not skip files (write stubs if logic is unclear). Any color in `brandingTokens[]` must be emitted as a reference to the matching shared token, not a hardcoded hex; any spacing/size/breakpoint/icon keyword in `sailExpression` must be translated via the fixed tables above, not invented. Also create the stub `<page>.service.ts` (the real HTTP service shell, left empty here and wired in the integrate task).
6. For every `migrationHints.complexityNotes` item, add a corresponding `// TODO: [migration]` comment in the generated code and note it in your summary.
7. Run the Angular tests with coverage (for example `ng test --code-coverage`, or the Jest equivalent) until all frontend tests pass on the mock service (GREEN) and the gates hold.
8. **Visual verification handoff.** After all frontend tests pass, `appian-interface-capture` runs in **verify** mode at the tier the task file assigns (`verifyTier`): Tier A checks structure only against `layoutTree`; Tier B additionally screenshots the live Angular route (`<angularUrl>/<slug>`) and diffs it by region against the Tier-B reference captured earlier, writing `<workspace>/appian/assessment/visual-diff/<slug>/diff-report.json` (verdict `PASS` / `PASS_WITH_GAPS` / `FAIL`). A `FAIL` (either tier) sends the page back to you: fix library tokens or parameters (rule 8), not component CSS. Do not mark the interface complete before the verdict is `PASS` or an approved `PASS_WITH_GAPS`.
9. Return a brief Markdown summary listing every file created, the library components installed, any TODOs raised, and these sections:
   - **Library used** - each manifest `id` and `selector` rendered for this interface.
   - **Library gaps** - each SAIL component with no `available` entry, with its placeholder location. These block the interface's visual verification until the gap is closed in `<styleLibrary>` (step 6a).
   - **Conflicts** - as described in "Source of truth for interfaces".
   - Coverage / CRAP result against the gates, and the visual-verify verdict once available.

**Complete when:** all unit + component tests pass with the mock service, line coverage and CRAP gates hold, visual output matches the Appian reference capture, every SAIL component is rendered from the Appian Style Library with no library gaps open, and no backend is required to run the app. Set the object GREEN (frontend) in `progress.json` / `migration-status.md`; Java starts for that feature only after Angular is GREEN (see the `java-appian-generation` skill).

## Integrate task (frontend part)

Owned by the stage-07 integrate task, listed here for completeness: implement `Real<Feature>Service extends <Feature>Service` with `HttpClient`; in `app.config.ts` swap `{ provide: FeatureService, useClass: RealFeatureService }`; run the Angular tests (all must still pass) and Playwright against the full stack. A failure means the contract was violated: fix the backend or the real service, not the test.

## Guiding principles

- **Complete stubs over partial implementations** - a file with `// TODO` stubs is better than a missing file.
- **Match the model exactly** - field names and types must match the analysis JSON; do not rename or coerce.
- **No external API calls** - all HTTP calls go through the generated service to `environment.apiUrl`; hardcode no URLs.
- **Secure by default** - when a choice would trade correctness for convenience (skipping a route guard, bypassing sanitization), choose correctness and leave a `// TODO: [migration]` comment.
- **Two kinds of shared style data, same rule** - `ssot/design-tokens.json` (custom per-app brand colors) and the static Appian spacing/size/breakpoint/button/icon tables (fixed platform constants) are both generated **once per app** into shared files, never duplicated per component.
- **Route matches the slug** - expose each interface page at the route path equal to its task-file slug (`/<slug>`), because `appian-interface-capture` verify navigates to `<angularUrl>/<slug>`.
- **Captured brand values over keyword tables** - when a captured `theme-vars.json` token exists for a style (Tier B), use it; the library default (fixed keyword tables) is the fallback everywhere else. There is no per-region measuring to reconcile.
- **Library before generation** - for interfaces, compose the Appian Style Library and never hand-write or Material-wrap a component the library already provides. A component the library lacks is a tracked gap, not an app component.
- **No Appian access** - rely on the analysis JSON, the contract files, the captures and the local `<styleLibrary>` (read-only).

## Guardrails that apply

See `../guardrails.md` and `../gates.md`.

- **Source read-only**: no Appian calls; only `appian-component-creator` (sandbox, interactive) and `appian-interface-capture` touch Appian/browser, never you.
- **Behaviour preservation / lift-and-shift**: the Angular output reproduces the Appian behaviour exactly, including known bugs; any intentional difference is recorded as a deviation, not silently "improved".
- **Scope discipline / no over-engineering**: generate only what the analysis and ADRs call for; no speculative patterns or extra abstractions; no component CSS overrides of library components; no Material in interfaces.
- **Quality gates never bypassed**: coverage and CRAP gates from config, no lowered thresholds, no skipped or assertion-free tests, no unapproved exclusions; do not report done below the gates.
- **Approval gates**: follow the approved ADRs and plan; if an ADR blocks the work, raise a `Q-###` rather than deviating.
- **No secrets/PII**: no secrets in frontend code or `environment.ts`; no PII in logs; no real tenant URLs in captured/fixture data.
- **Security controls are features**: route guards from `security.roleMap` and sanitized HTML binding are required behaviour, not optional hardening.
