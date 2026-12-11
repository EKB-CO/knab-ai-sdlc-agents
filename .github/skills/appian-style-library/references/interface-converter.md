# Interface converter procedure

## Key distinction

| Thing | What it is | Where it lives | Who creates it |
|---|---|---|---|
| `a!dropdownField`, `a!cardLayout`, etc. | **Built-in SAIL component** from the Appian Components palette | `interface_components/` | `component-creator` |
| `rule!ESC_CSAAllRecordsPage`, `rule!CSA_CMPT_LandingPageAlertCard`, etc. | **Custom Appian interface** (an expression rule you can open in Appian Designer) | `examples/` | `interface-converter` |

You **only** convert interfaces → `examples/`. You never create library components in `interface_components/`; call `component-creator` for that.

You convert an Appian interface (given as SAIL code, interface name, UUID, or Appian site URL) to Angular and vanilla JS, using the Style library's pre-built components wherever possible.

## Working directory

The Style library root (the `knab-appian-style-library` checkout, resolved as described in the skill's "Locating the Style library"; it contains `library-manifest.json`, `interface_components/`, `examples/` and `scripts/`). All relative paths below are relative to it. Never run in or write to the shared agents catalog.

---

## Step 0 — Understand the input

Determine which input form was given:

| Form | How to handle |
|---|---|
| SAIL code (starts with `a!` or is a multi-line expression) | Use directly — skip to Step 2 |
| Path to a raw Appian source file or folder (`.sail`, interface/expression-rule export) in the project | Read it directly (read-only, never modify it); treat as SAIL code and skip to Step 2. For a folder, convert each interface as its own example and resolve `rule!X` calls against the other files there first |
| Interface name (e.g. `AD_ITSupportAdminDashboard`) | Fetch via MCP in Step 1a |
| UUID (32-char hex or xxxxxxxx-xxxx-... form) | Fetch via MCP in Step 1b |
| Appian site URL (contains `/suite/`) | Extract UUID or name from the URL, then Step 1b/1a; fall back to Playwright in Step 1c |

---

## Step 1 — Fetch SAIL code if not provided directly

Steps 1a–1c need the Appian MCP/browser tools. **If those tools are not available, or the user said to work from raw source files only, do not attempt them**: use SAIL from the files or from the pasted text. If a `rule!X`, record type, constant or other object referenced by the SAIL is not in the provided files, do not invent it: use a clearly commented placeholder, mock the data (Step 4d) and list it under open items in the Step 8 report.

### Step 1a — Fetch by name

Call `mcp__appian__listInterfaces()`. Find the interface whose name matches. Then call `mcp__appian__getInterface({ interfaceId: <uuid> })` and extract the SAIL expression from `definition` or `body`.

### Step 1b — Fetch by UUID

Call `mcp__appian__getInterface({ interfaceId: <uuid> })` directly.

### Step 1c — Fetch from a site URL via Playwright

If the URL points to a live Appian site page, use `mcp__rea__capture_browser_scenario` to navigate to it and extract the page SAIL expression. Navigate to the URL, then run:

```js
// Return the full SAIL expression of the current page interface (copy from the design tooltip if visible, or from the page source SAIL definition)
document.title
```

If Playwright cannot extract SAIL from the URL, ask the user to paste the SAIL code directly.

---

## Step 2 — Decide the output folder name

Derive a **kebab-case** slug from the interface name or the SAIL root function:

- `AD_ITSupportAdminDashboard` → `ad-it-support-admin-dashboard`
- `ESC_CSALeadSummary` → `esc-csa-lead-summary`
- Remove `a!` prefix if the root function is used as the slug.

The output folder is: `examples/{slug}/`

---

## Step 3 — Inventory available library components

Read `library-manifest.json`:

```bash
node -e "const m=require('./library-manifest.json'); m.components.forEach(c=>{ const sails=Array.isArray(c.sail)?c.sail:[c.sail]; sails.forEach(s=>console.log(s,'→',c.selector,'(',c.id,')')); })"
```

Also note the `planned` list — these SAIL functions have **no library component yet** and require custom handling (Step 5).

Keep this mapping in memory for the SAIL→Angular translation in Step 4.

---

## Step 4 — Translate SAIL to Angular

Work through the SAIL tree **top-down**, applying the rules below.

### 4a — Expression mapping (from library-manifest.json `conversion.expressionMapping`)

| SAIL | Angular |
|---|---|
| `ri!name` | `input()` signal on the page component |
| `local!name` | `signal()` for mutable state; `computed()` for derived values |
| `a!defaultValue(value, default)` | `value ?? default` (or `value \|\| default` for empty text) |
| `if(condition, a, b)` | ternary in TS; `@if / @else` in template |
| `a!forEach(items, expr)` | `@for (item of items; track ...) ` in template; `fv!item` → loop variable; `fv!index` → `$index + 1` |
| `showWhen: false` | wrap the element in `@if`; never use the `showWhen` input to hide—that keeps the DOM alive |
| `char(10)` | `'\n'` |
| `& / concat()` | template literal or `+` |
| `text(value, format)` | Angular `DatePipe` / `DecimalPipe` / `CurrencyPipe` with the user locale |
| `ri!record[recordType!X.fields.{uuid}field]` | `ri.record.fieldName` where `fieldName` is the last segment after the UUID; resolve at migration time |
| `recordType!X.fields.{uuid}field.properties.{displayName}displayName` | replace with the literal display name; query MCP `mcp__appian__getRecordType` if unknown |
| `a!recordLink` | `{ type: 'recordLink', label, recordType, identifier }` and an `APPIAN_LINK_RESOLVER` provider |
| `a!safeLink` | `{ type: 'safeLink', uri, openLinkIn? }` |
| `a!dynamicLink / a!submitLink` | `{ type: 'dynamicLink', value, label }` and a `(linkClick)` handler |
| `a!isPageWidth(...) / a!isNativeMobile()` | `matchMedia(...)` with Appian breakpoints: PHONE ≤480, TABLET_PORTRAIT 481–768, TABLET_LANDSCAPE 769–1024, DESKTOP 1025–2048, DESKTOP_WIDE ≥2049 |
| `rule!X(...)` | inline sub-rule contents using existing library components (do NOT create new Angular components) |

### 4b — Component translation

For each SAIL function in the tree:

1. Look up the library component in the mapping from Step 3.
2. If found → use the library selector with the same parameter names as inputs. The `contents` parameter becomes projected content (`<ng-content>`). `showWhen` becomes `@if`.
3. If in the `planned` list → go to Step 5.
4. If completely unknown → go to Step 5.

### 4c — Nested interfaces (`rule!X(...)`)

`rule!X()` calls are **custom Appian interfaces**, not palette components. Each one must be converted as its own full standalone example — the same four-file structure (`examples/{slug}/angular/`, `examples/{slug}/index.html`, etc.) — and then imported by the parent Angular component.

**Do not inline them.** The parent's template references the sub-interface's selector, exactly as the original SAIL uses `rule!X()`.

Workflow:

1. For each `rule!X(param: value, ...)` encountered in the SAIL:
   a. Derive the slug: `rule!ESC_CSAAllRecordsPage` → `esc-csa-all-records-page`.
   b. Check whether `examples/{slug}/` already exists. If yes, skip to (d).
   c. Run `interface-converter` on that interface (fetch its SAIL via MCP if not provided). This creates `examples/{slug}/angular/{slug}.component.ts` etc.
   d. Import the resulting component class in the parent's `.component.ts`.
   e. Use its selector in the parent's template, passing parameters as inputs.

2. `ri!param` values passed to the sub-rule become `@Input` signals on the sub-interface component; call-site arguments become `[input]="value"` bindings.

See `examples/csa-sales-pipeline-dashboard/angular/csa-sales-pipeline-dashboard.component.ts` for how `CsaCmptLandingPageAlertCardComponent`, `CsaCmptLandingPageTaskCardComponent` and `EscCsaAllRecordsPageComponent` are imported and used as selectors.

### 4d — Record data (`a!recordData`, `a!queryEntity`, `a!queryRecordType`)

These become backend REST calls in the final app. For the example output, **mock** the data with realistic-looking values (use whatever the live interface shows, or leave clearly commented placeholder arrays). Note in the output report that live queries need a backend.

### 4e — `a!richTextItem`, `a!richTextIcon`, etc.

Use the TypeScript builder functions from `rich-text-display-field.types.ts`:

```ts
import { richTextItem, richTextIcon, richTextImage } from '../../../interface_components/rich-text-display-field/angular/rich-text-display-field.types';
```

Never pass raw object literals `{ text: '...', style: '...' }` — the builder functions are required.

---

## Step 5 — Handle SAIL functions not in the library

For each SAIL function that has no library component, follow this two-stage process: **create the library component first, then use it**.

### 5a — Delegate to `component-creator`

Hand off to the `component-creator` procedure (the `appian-component-creator` agent, or follow [component-creator.md](component-creator.md)) with the SAIL function name, e.g.:

> "create a!dropdownField component"

Wait for `component-creator` to finish. It will:
- Fetch the real property spec from Appian 26.10 docs
- Measure CSS from the live Appian environment (MCP + Playwright)
- Generate all 6 scaffold files under `interface_components/`
- Append the manifest entry to `library-manifest.json`

After it completes, re-run the manifest inspection command from Step 3 to pick up the new selector, then continue with Step 4 as if the component had always been in the library.

### 5b — Fallback: custom component in the example folder (only when `component-creator` cannot proceed)

Use this fallback **only** when `component-creator` explicitly cannot create the component — for example, when:
- The SAIL function is not in the Appian 26.10 docs (unverified name, portal-only, or AI-only component)
- The live Appian environment is unreachable and CSS cannot be measured

In that case, write a minimal custom component directly in the example folder:

| Situation | Strategy |
|---|---|
| Purely display (no user interaction) | Write a minimal standalone Angular component in `examples/{slug}/angular/` with inline styles. Comment it `/* custom: library component pending — component-creator blocked because: <reason> */`. |
| Input (saveInto pattern) | Write a minimal Angular component with `input()` signals and a `(valueChange)` output matching the SAIL value type. Comment it `/* custom input: library component pending */`. |
| Structural/layout | Approximate with `<div>` / `<section>` and CSS; comment why. |

**Never** write a fallback component into `interface_components/` — custom stop-gap components live in the example folder only.

---

## Step 6 — Write the output files

Write exactly these four files:

### `examples/{slug}/angular/{slug}.component.ts`

Follow the canonical pattern from `examples/ad-it-support-admin-dashboard/angular/ad-it-support-admin-dashboard.component.ts`:

- Standalone component (`standalone: true`)
- `ChangeDetectionStrategy.OnPush`
- Import every used library component from `../../../interface_components/...`
- Provide `APPIAN_LINK_RESOLVER` if any `a!recordLink` / `a!documentDownloadLink` appears in the SAIL
- Mock record data as `readonly` constants above the class with clearly commented placeholder values
- Signals for state (`signal()`, `computed()`)
- One `output()` per user action (dynamic links, buttons, record actions, search, refresh)
- Template as an inline string in `@Component`; keep it readable

### `examples/{slug}/angular/{slug}.component.spec.ts`

Cover at minimum:
- Component creates without error
- Key read-only content renders (spot-check one label or heading text)
- `showWhen: false` elements are absent from the DOM
- If the interface has inputs: changing an input value triggers `valueChange`
- If the interface has buttons: clicking emits the right output

### `examples/{slug}/{slug}.js`

Vanilla JS version using `window.Appian*` globals from `interface_components/`. Follow `examples/ad-it-support-admin-dashboard/ad-it-support-admin-dashboard.js` as the reference. Mount to `document.getElementById('app')`.

### `examples/{slug}/index.html`

Demo page. Follow `examples/ad-it-support-admin-dashboard/index.html`. Link every CSS file and script needed in correct dependency order:

1. Font CSS (`@fontsource/open-sans`)
2. `icons/icons.css`
3. Each used library component's CSS (in `dependsOn` order from the manifest)
4. Each used library component's `properties.js` then `{name}.js` (same order)
5. The example's own `{slug}.js`

---

## Step 7 — Verify

```bash
node -e "JSON.parse(require('fs').readFileSync('library-manifest.json','utf8')); console.log('manifest OK')"
ng test --include="examples/{slug}/**/*.spec.ts" --watch=false --no-progress 2>&1 | tail -30
```

If `ng test` is not available in the current shell, report the command the user should run.

---

## Step 8 — Print the output report

After writing all files, print a report with these sections:

### Output location
- `examples/{slug}/angular/{slug}.component.ts` — Angular component
- `examples/{slug}/angular/{slug}.component.spec.ts` — unit tests
- `examples/{slug}/{slug}.js` — vanilla JS
- `examples/{slug}/index.html` — demo page (open in a browser to preview)

### How to test
- **Unit tests:** `ng test --include="examples/{slug}/**/*.spec.ts" --watch=false`
- **Browser preview:** open `examples/{slug}/index.html` directly in a browser (no build step needed — it links library files via relative paths)
- **Angular app:** copy the four Angular files into your app's `src/app/shared/appian-style-library/` following the manifest `installRule`, then import `{PascalSlug}Component` into your module or route

### How the work was done

List every SAIL function encountered and what happened to it:

| SAIL function | Library component used | Notes |
|---|---|---|
| `a!sectionLayout` | `appian-section-layout` | library match |
| `a!dropdownField` | `appian-dropdown-field` | created by component-creator (was in `planned`) |
| `a!wizardLayout` | custom (example-only) | component-creator blocked: not in Appian 26.10 docs |
| … | … | … |

For each component that was created by `component-creator`, note:
- The SAIL function name and the new library selector
- Whether MCP + Playwright were used to measure CSS, and the test interface UUID

For each fallback custom component (component-creator could not proceed), explain:
- Why component-creator was blocked (e.g., unverified SAIL name, unreachable environment)
- What visual approximation was made and what is missing
