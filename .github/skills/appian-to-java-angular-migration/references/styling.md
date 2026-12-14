# Styling: design tokens, CSS Profiles and the Appian vocabulary

Source: the reusable-styling section of the original Appian migration pipeline (Alina Demydova), adapted. Used by `angular-generation` and `documentation`. Brand values live in `<workspace>/appian/ssot/design-tokens.json`; generated Angular code reads them once.

> **Merge change:** `migration-output/` paths are `<workspace>/appian/`; the generated app is `<angularTarget>/`; the Style Library checkout is `<styleLibrary>` (read-only).

## Reusable styling (design tokens)

Appian doesn't store interface styling as CSS — colors come from a mix of built-in semantic tokens (`"PRIMARY"`/`"SECONDARY"`/`"ACCENT"` in SAIL components) and app-specific constants (`cons!NZC_CUSTOM_ACCENT_COLOR`, `cons!NZC_SERVICE_REQUEST_COLORS`, etc.). To make sure every generated interface reuses the same brand colors instead of each one picking its own shade, the pipeline threads a **design token** through three existing steps rather than adding a new one:

1. **Analyse** — `appian-analyser` scans each object's SAIL/expression source for `cons!` references used in a color/style/image context, resolves each one's literal value with `getConstant`, and records it in that object's `analysis/<Name>.json` as `brandingTokens[]`.
2. **Document** — the documentation procedure (`technical-lead`) merges every object's `brandingTokens[]`, every captured page's `theme-vars.json` (`"source": "captured"`, the resolved `--appian-*` values; highest priority), plus (if provided) a manually-exported CSS Profile file, into one de-duplicated, app-wide `ssot/design-tokens.json`, with a stable CSS custom property name per value and a record of every object that uses it.
3. **Generate** — `angular-developer` reads `ssot/design-tokens.json` once (not per object) and emits a single `src/styles/tokens/_design-tokens.scss` containing a `:root { --nzc-accent-color: #...; }` block plus matching SCSS variables, used by non-interface code. For interfaces, the same brand values are written as overrides of the Appian Style Library's own CSS tokens in `src/styles.scss` (e.g. `--sl-accent`, `--rt-accent`, `--ai-accent`), so every library component an interface uses picks up the brand colors. Material, where used at all, is mapped from the same tokens only for non-interface features.

This keeps styling **data-driven and centralized**: a brand color is extracted once, reviewed once in `design-tokens.json`, and consumed everywhere — changing it later means editing one constant's value and re-running Document + Generate, not hunting through every component's stylesheet.

### CSS Profiles — Appian's actual CSS, and why it can't be auto-extracted (yet)

Appian has a separate, more literal styling mechanism than `cons!` constants: **CSS Profiles** (see [CSS Profile Properties](https://docs.appian.com/suite/help/26.6/css-properties.html)), attached to a Site or Portal. A CSS profile is a plain list of `property-name: value` lines — real CSS values for things like `negative-on-light-color`, `base-font-size`, `heading-large-font-size`, `input-box-semi-rounded-border-radius`, `tooltip-box-shadow`, `card-box-shadow`, and ~35 other component-chrome properties. If the NZC app (or any app) has a CSS profile configured, it is the single most authoritative source for standardized spacing/typography/shape/shadow values across the whole app — far better than reverse-engineering them from scattered SAIL expressions.

**DEV MCP limitation recorded for the previously checked bundle:** the installed `appian-dev-mcp-server` SDK (`lcp_api_plugin_client`) did not expose a CSS Profile model/tool in that check. Treat this as a version-specific finding, not a guarantee about every release. Direct CSS Profile definition extraction through **DEV MCP** needs to be rechecked after upgrades; **MCP** runtime tools are not a substitute for that design-time API. Browser capture can still collect resolved theme values for the captured page/state.

**Workaround wired into the pipeline**: the documentation procedure (`technical-lead`) accepts an optional, manually-exported file at `<workspace>/appian/source/css-profile.txt` — copy-paste the property list straight from the Appian Designer CSS profile editor (it's already in the exact `property-name: value` format the docs describe). If present, it's parsed into `design-tokens.json` entries with `"source": "css_profile"`, which take priority over any `cons!`-derived value or Angular/Material default covering the same concern. If no export is provided, the generated app uses Angular Material's own defaults for that concern instead of guessing at Appian's values.

> If a future **Dev MCP** version adds CSS Profile API support, this workaround can be replaced with a direct `appian-analyser` extraction step — the `design-tokens.json` schema already has a place for it (`"source": "css_profile"`).

### Appian's fixed design-system vocabulary (spacing, sizing, grids, buttons, icons)

Separate from app-specific brand colors, Appian also ships a **fixed, platform-wide** vocabulary that's identical in every app and never needs extracting from the environment — it's already documented and already present verbatim in every `sailExpression`:

- Spacing/margin/padding keywords (`"NONE"`/`"DENSE"`/`"STANDARD"`/`"SPARSE"`/`"EVEN_MORE_SPARSE"`) and size keywords (`"TINY"`...`"EXTRA_LARGE"`).
- Responsive breakpoints (`"PHONE"`/`"TABLET_PORTRAIT"`/`"TABLET_LANDSCAPE"`/`"DESKTOP"`/`"DESKTOP_WIDE"`, used in `a!isPageWidth`).
- Border/corner styles (`"LIGHT"`/`"STANDARD"`/`"HEAVY"`, `"SQUARED"`/`"SEMI_ROUNDED"`/`"ROUNDED"`) and button `style`/`color` combinations (`"SOLID"`/`"OUTLINE"`/`"GHOST"`/`"LINK"` × `"ACCENT"`/`"STANDARD"`/`"NEGATIVE"`/etc.).
- Three distinct icon systems (full reference: [Appian Icons](https://docs.appian.com/suite/help/26.9/Appian_Icons.html)): **standard icons** (`a!richTextIcon`/`a!buttonWidget` `icon:`) are Font Awesome names and map 1:1 to `@fortawesome/angular-fontawesome`; **indicator icons** (`a!iconIndicator()`) and **news event icons** (`a!iconNewsEvent()`) are small, fixed, Appian-specific pictogram sets with no Font Awesome equivalent and are wrapped once in shared `app-indicator-icon`/`app-news-event-icon` components.

For interfaces this vocabulary is handled by the Appian Style Library, which takes the keywords directly and carries its own scale, so `angular-developer` does not emit `_appian-scale.scss` or shared icon components for interfaces. The tables remain as a reference for non-interface code. Because this vocabulary is fixed rather than app-specific, there's no `appian-analyser`/the documentation procedure (`technical-lead`) extraction step for it — only a static reference the generator applies consistently every time.

---
