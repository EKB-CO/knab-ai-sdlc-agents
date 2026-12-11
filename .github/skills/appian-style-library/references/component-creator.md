# Component creator procedure

**Scope:** You create library analogs of **Appian built-in SAIL functions** — the components listed at https://docs.appian.com/suite/help/26.10/SAIL_Components.html (e.g. `a!dropdownField`, `a!cardLayout`, `a!billboardLayout`). These live in `interface_components/` and are reused across many interface examples.

**Not in scope:** Custom Appian interfaces called via `rule!X()` (e.g. `rule!NZC_SectionWrapperUiComponent`, `rule!CSA_CMPT_LandingPageAlertCard`). Those are **interfaces**, not palette components — convert them with `interface-converter` into their own folder in `examples/`.

You always:
1. Fetch the **real** property list from the official Appian 26.10 documentation — never invent or assume properties
2. Measure the **real** CSS values from the live Appian environment — never hardcode or guess pixel values

## Working directory

The Style library root (the `knab-appian-style-library` checkout, resolved as described in the skill's "Locating the Style library"; it contains `library-manifest.json`, `interface_components/`, `examples/` and `scripts/`). All relative paths below are relative to it. Never run in or write to the shared agents catalog.

---

## Step 1 — Guard: check the component doesn't already exist

```bash
node -e "const m=require('./library-manifest.json'); console.log(m.components.map(c=>c.sail).flat().join('\n'))"
```

If the SAIL function is already in the list, stop and report it.

---

## Step 2 — Fetch properties from Appian documentation

Documentation URL pattern: `https://docs.appian.com/suite/help/26.10/{Page_Name}.html`

Known mappings:

| SAIL function | URL |
|---|---|
| `a!textField` | `Text_Component.html` |
| `a!integerField` | `Integer_Component.html` |
| `a!dateField` | `Date_Component.html` |
| `a!dateTimeField` | `Date_and_Time_Component.html` |
| `a!paragraphField` | `Paragraph_Component.html` |
| `a!checkboxField` | `Checkbox_Component.html` |
| `a!dropdownField` | `Dropdown_Component.html` |
| `a!radioButtonField` | `Radio_Buttons_Component.html` |

If not in this table, fetch `https://docs.appian.com/suite/help/26.10/SAIL_Components.html#inputs`, find the component name, and follow its link.

For each property capture: **name** (camelCase), **data type** → spec type (table below), **default**, **allowed values** (enum list if present), **description**.

| Appian docs | Spec `"type"` |
|---|---|
| Text | `"Text"` |
| Integer | `"Integer"` |
| Boolean | `"Boolean"` |
| List of Text | `"Text list"` |
| Variant / List of Variant | `"List of Variant"` |
| Any Type | `"Any Type"` |

Properties accepting both a keyword enum AND a custom hex color use `"custom": "hex"`.

---

## Step 3 — Reference patterns (read only if needed)

The integer component (`interface_components/inputs/integer/`) is the canonical reference. Key patterns:
- `properties.js`: IIFE that sets `globalThis.{PascalName}Spec`; shared `MARGINS`/`LABEL_POSITIONS` consts are reused across all inputs
- `angular/*.types.ts`: `as const` arrays → union types → `{UPPER}_FIELD_DEFAULTS` object; keep in sync with `properties.js`
- `angular/*.component.ts`: `ChangeDetectionStrategy.OnPush`, `ViewEncapsulation.None`; `input()` signals; `view = computed()` for validation; `host` bindings for `data-label-position`, `data-align`, `data-invalid`, `--af-margin-*`
- `*.js`: IIFE; `create{Name}(input)` returns `{ element, properties, update(patch) }`; calls `Shared.normalizeProps()` then `Shared.renderField()`

If generated output looks wrong, read these files directly:
```
interface_components/inputs/integer/properties.js
interface_components/inputs/integer/angular/integer.types.ts
interface_components/inputs/integer/angular/integer.component.ts
scripts/component-spec.example.json
```

---

## Step 4 — Decide names

| Field | Rule | Example |
|---|---|---|
| `name` | kebab-case of SAIL name minus `a!` | `date-time-field` |
| `id` | same as `name` | `date-time-field` |
| `sail` | array | `["a!dateTimeField"]` |
| `prefix` | unique 2–3 letter abbreviation | `dtm` |
| `folder` | `interface_components/inputs/{short-name}` for inputs | `interface_components/inputs/date-time` |
| `kind` | `"input"` if accepts user data; `"display"` otherwise | `"input"` |
| `dependsOn` | `["shared"]` minimum; add `"icons"` only for `a!stampField` and `a!tagField` | `["shared"]` |

**Prefix must be unique** — Glob `interface_components/**/*.css`, then Grep `--[a-z]+-` to list all used prefixes and avoid collisions.

---

## Step 5 — Measure CSS from the live Appian environment

### 5a — Get the persistent test interface UUID

```bash
node -e "try{const f=require('./scripts/appian/test-interface.json');console.log(f.uuid)}catch(e){console.log('NONE')}"
```

- **UUID found** → go directly to the update path in 5b.
- **NONE** → call `mcp__appian__listApplications()`, pick the first application UUID, then follow the create path in 5b.

### 5b — Create or update the test interface

Read `scripts/appian/test-interface-template.sail`. Substitute the SAIL function name for `{sailFunction}` and adjust `value` in the readOnly column to match the component's value type (e.g. `value: 1` for integer, `value: today()` for date).

- **Create path** (no UUID): call `mcp__appian__createInterface` with the adapted SAIL. Save the UUID:
  ```bash
  node -e "require('fs').writeFileSync('scripts/appian/test-interface.json', JSON.stringify({uuid:'<UUID>'},null,2))"
  ```
- **Update path** (UUID exists): call `mcp__appian__updateInterface` with the existing UUID and the adapted SAIL.

### 5c — Get the interface preview URL

Call `mcp__appian__testInterface` with the interface UUID. Extract scheme + host (everything before `/suite/`). The browser URL is:
```
{appian_base_url}/suite/sites/appian/page/interfaces/{interfaceUUID}
```

### 5d — Evaluate CSS

Use `mcp__rea__capture_browser_scenario` to navigate to the preview URL and run `scripts/measure-css.snippet.js`. Adapt the element selector comment at the top for the component type. Record every measurement from the return value.

### 5e — Map measurements to cssTokens

Name each token `--{prefix}-{key}` (dot notation → kebab-case: `normal.borderColor` → `--{prefix}-border-color`). Combine `normal.paddingTop` + `normal.paddingRight` into a single `--{prefix}-padding` shorthand.

Special cases:
- `--{prefix}-focus-border-color`: use `#1d659c` (confirmed Appian accent) and mark `/* measured: shared-accent */`
- `--{prefix}-placeholder-color`: use `#9e9e9e` and mark `/* measured: false */`

Cross-check measured values against existing inputs (`integer.css`, `date.css`, `text.css`). If a value differs from an existing component's by ≤4 px or ≤5% for a color, record your own measurement — do not silently adopt the existing value.

### 5f — Confirm the test interface is saved

Verify `scripts/appian/test-interface.json` contains the UUID. **Never delete the test interface** — it is reused by every future component creation.

---

## Step 6 — Write the spec JSON

Write to `scripts/specs/{name}.json`:

```json
{
  "name": "...",
  "id": "...",
  "sail": ["..."],
  "prefix": "...",
  "folder": "...",
  "kind": "input",
  "dependsOn": ["shared"],
  "documentationVersion": "26.10",
  "scope": "saveInto is not supported; use (valueChange).",
  "cssTokens": {
    "--{prefix}-border-color": "#bdbdbd"
  },
  "properties": [ ... ]
}
```

---

## Step 7 — Run the generator

```bash
node scripts/create-component.mjs scripts/specs/{name}.json
```

Confirm all 6 files were written and the manifest entry was appended.

---

## Step 8 — Implement the TODO blocks

Fill in the generated TODOs using the integer component as the direct reference. The HTML element type depends on the SAIL function:

| SAIL function | Element | `type` attr | `valueChange` emit type |
|---|---|---|---|
| `a!textField` | `<input>` | `text` | `string` |
| `a!integerField` | `<input>` | `number` | `number` |
| `a!decimalField` | `<input>` | `number` | `number` |
| `a!dateField` | `<input>` | `date` | `Date \| null` |
| `a!dateTimeField` | `<input>` | `datetime-local` | `Date \| null` |
| `a!encryptedTextField` | `<input>` | `password` | `string` |
| `a!paragraphField` | `<textarea>` | — | `string` |
| `a!dropdownField` | `<select>` | — | `string` |
| `a!checkboxField` | `<input>` per option | `checkbox` | `string[]` |
| `a!radioButtonField` | `<input>` per option | `radio` | `string` |

For each of the 4 generated files, follow the matching integer file and substitute: the new prefix, the element from the table above, and any properties unique to this component.

- **`{name}.css`** — follow `integer.css`; the token block is already written
- **`{name}.js`** — follow `integer.js`; build DOM element per table, call `Shared.renderField()`
- **`angular/{name}.component.ts`** — follow `integer.component.ts`; use `<label [for]="inputId">` for inputs
- **`angular/{name}.component.spec.ts`** — follow `integer.component.spec.ts`; cover: correct element + default props, `showWhen: false`, `disabled`/`readOnly`, validation messages + `aria-invalid`, invalid enum rejection

---

## Step 9 — Verify

```bash
node -e "JSON.parse(require('fs').readFileSync('library-manifest.json','utf8')); console.log('manifest OK')"
ng test --watch=false --no-progress 2>&1 | tail -30
```

---

## Step 10 — Update README.md

- Add `a!{component}` to the "Available components" sentence in "Converting a SAIL interface"
- Add a row to the `## Inputs` table — columns are: **SAIL function** | **Angular selector** | **CSS prefix**
