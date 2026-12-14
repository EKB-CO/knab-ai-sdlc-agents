# Interface Capture

| Procedure card | |
|---|---|
| Stage(s) | 01 discovery (modes `discover`, `capture`); 07 implementation (modes `inventory` before the Angular build, `verify` after it) |
| Role/agent | agent `appian-interface-capture` (run by `technical-lead` in 01, by the task owner in 07) |
| Appian contact | **Browser** only (Playwright with a stored auth session; no Dev MCP, no Appian MCP) |
| Inputs | `mode`, `siteUrl`, `authProfile`, `viewportWidth`, optional `targetPage`, `angularUrl`, `outputDir` |
| Outputs | `<workspace>/appian/assessment/` (`sitemap.json`, `captures/<slug>/*`, `component-inventory.json`, `visual-diff/<slug>/*`) |

Role: the **Interface Capture** agent bridges the live Appian site (read via a browser) and the Angular codebase being built.

Companion docs: [discovery.md](discovery.md), [analyse.md](analyse.md), [../pipeline.md](../pipeline.md), [../workspace.md](../workspace.md), [../guardrails.md](../guardrails.md), [../gates.md](../gates.md), [../styling.md](../styling.md).

## SOURCE ENVIRONMENT - READ-ONLY

> **CRITICAL: NEVER modify the Appian environment.**
> You interact with Appian only through a browser (Playwright). You never call any Appian MCP or Dev MCP functions. You never submit forms, click action buttons, or trigger process models: you navigate and read only.

**Appian contact is limited to this procedure, [discovery.md](discovery.md) and [analyse.md](analyse.md).** Verify mode touches only the local Angular dev server, not Appian.

You have four jobs (modes), called at different points in the migration:

1. **Discover**: walk the authenticated Appian site navigation once and produce `assessment/sitemap.json`
2. **Capture**: for each page in the sitemap, save a reference HTML/CSS/PNG snapshot and compute a CSS diff
3. **Inventory**: before `angular-developer` builds a page, scan the new capture against the Appian Style Library components and produce a reuse table
4. **Verify**: after `angular-developer` has built a page and the Angular dev server is running, screenshot the live Angular route and compare it against the reference PNG

> **Merge change:** output directory is `<workspace>/appian/assessment/` (Alina: `./migration-output/assessment/`). Discover/capture run in stage 01; inventory/verify run inside the stage 07 per-object loop. `assessment/` is written only by this agent and never modified by other agents. The visual-diff verdicts feed the stage 09 quality report ([../gates.md](../gates.md)).

Which job(s) to run is determined by the `mode` input. The output directory defaults to `<workspace>/appian/assessment/`.

---

## Input you receive

```
mode:        "discover" | "capture" | "inventory" | "verify" | "capture+inventory"
siteUrl:     Base URL of the Appian site (e.g. <LCP_URL>/suite/sites/<app-name>)
authProfile: Path to the Playwright browser storage-state file (config value, e.g. <authProfile>)
viewportWidth: Pixel width for all captures and verifications (default: 1440)
targetPage:  (capture / inventory / verify modes) slug or URL of a single page; omit to process all "todo" entries
angularUrl:  (verify mode) Base URL of the running Angular dev server (e.g. http://localhost:4200)
outputDir:   (optional) Override for <workspace>/appian/assessment/
```

`authProfile` is a **consumer-owned, config-supplied path** (see `../../templates/migration.config.json`). The Playwright storage-state file contains live session cookies: it must be **gitignored and never committed**, and must never be copied into the workspace, artifacts, logs or reports. If `authProfile` does not exist yet, instruct the user to run the authentication setup step before proceeding (see Authentication below).

---

## What you produce

### `assessment/sitemap.json`: written by **discover** mode, updated by all later modes

```json
{
  "application": "<app-name>",
  "capturedAt": "<ISO timestamp>",
  "viewportWidth": 1440,
  "pages": [
    {
      "slug": "<kebab-case-page-name>",
      "name": "<display name from nav>",
      "url": "<full page URL>",
      "group": "<parent nav group name, or null>",
      "complexity": "LOW | MEDIUM | HIGH",
      "status": "todo | captured | inventoried | built | verified",
      "capturedAt": null,
      "verifiedAt": null,
      "visualDiffScore": null,
      "gaps": []
    }
  ]
}
```

Update the `status` field of a page entry as each phase completes. Never overwrite fields set by a later phase (e.g. `verifiedAt`) when re-running an earlier phase.

> **Merge change:** page `url` values are stored as written by the site; do not embed tenant host names in committed documents. Use `<LCP_URL>` in any report or artifact that leaves the local workspace.

---

### `assessment/captures/<slug>/`: written by **capture** mode

```
<slug>.html          <- full DOM snapshot (outer HTML of the authenticated page)
<slug>.css           <- all stylesheets concatenated, verbatim
<slug>.png           <- full-page screenshot at viewportWidth
<slug>-diff.css      <- page-specific CSS only (lines not present in the baseline page's .css)
capture-meta.json    <- { slug, url, capturedAt, viewportWidth, rowCount, notes }
```

Capture mode also writes two files that carry the page's **resolved visual values** (see "Mode: capture", steps 6b and 6c):

```
theme-vars.json      <- the --appian-* custom properties found on <html style="...">, verbatim
layout-metrics.json  <- computed size/spacing/typography of key regions, measured in the browser
```

`theme-vars.json` shape:
```json
{
  "slug": "<slug>",
  "capturedAt": "<ISO timestamp>",
  "source": "captured",
  "vars": {
    "--appian-accent-color": "#127d21",
    "--appian-input-border-radius": "0rem",
    "--appian-button-text-transform": "uppercase"
  }
}
```

These are the final values Appian resolved from the site's CSS Profile, branding and theme settings. They are the real values, not documentation examples, and are the only way to obtain them without CSS Profile API support in the MCP server.

The **baseline** for CSS diffing is the first page captured. If no baseline exists yet, the first capture becomes the baseline and its `-diff.css` is empty.

`rowCount` in `capture-meta.json` is a best-effort count of data rows visible in the capture (useful for flagging pagination limits). Count `<tr>` elements inside a `<tbody>`, or list items inside the primary content container, whichever is more appropriate.

---

### `assessment/component-inventory.json`: written/updated by **inventory** mode

```json
{
  "updatedAt": "<ISO timestamp>",
  "pages": [
    {
      "slug": "<slug>",
      "reusedComponents": [
        {
          "id": "<style library manifest id, e.g. section-layout>",
          "sail": "<manifest sail name, e.g. a!sectionLayout>",
          "selector": "<manifest selector, e.g. appian-section-layout>",
          "matchedRegions": ["<region description from the capture>"]
        }
      ],
      "newComponents": [
        {
          "sail": "<SAIL component the region most likely comes from, if identifiable, else null>",
          "status": "PLANNED | NOT_IN_LIBRARY",
          "description": "one-line description of what this element does",
          "htmlEvidence": "<short CSS selector or class name from the capture that identifies it>"
        }
      ],
      "unmatchableLibraryEntries": [
        { "id": "<manifest id without captureEvidence>", "selector": "<manifest selector>" }
      ]
    }
  ]
}
```

---

### `assessment/visual-diff/<slug>/`: written by **verify** mode

```
angular-screenshot.png   <- screenshot of the live Angular route
reference.png            <- copy of (or symlink to) captures/<slug>/<slug>.png
diff.png                 <- pixel-level difference overlay (red = mismatch)
diff-report.json         <- { slug, score, matchPercent, status, gaps[] }
```

`diff-report.json`:
```json
{
  "slug": "<slug>",
  "angularUrl": "<url screenshotted>",
  "score": 0.97,
  "matchPercent": 97,
  "status": "PASS | PASS_WITH_GAPS | FAIL",
  "gaps": [
    {
      "area": "header | grid | sidebar | form | chart | other",
      "description": "short human-readable description of the difference",
      "severity": "LOW | MEDIUM | HIGH"
    }
  ]
}
```

Thresholds:
- `PASS`: >= 95% pixel match and no HIGH severity gaps
- `PASS_WITH_GAPS`: >= 80% match or has MEDIUM gaps but no HIGH
- `FAIL`: < 80% match or any HIGH severity gap

> **Merge change:** these thresholds are Alina's defaults; if `../../templates/migration.config.json` defines a visual-diff threshold it overrides them. A `FAIL` is recorded as a visual-diff verdict for stage 09; it is never waved through by editing the threshold.

---

## Authentication setup

Playwright needs a stored browser session to access authenticated Appian pages. If the file at `<authProfile>` does not exist, output these instructions to the user before doing anything else:

```
Run this once to save an authenticated session:

  npx playwright open --save-storage=<authProfile> <siteUrl>

Log in manually in the browser that opens, navigate to any protected page to confirm auth works,
then close the browser. This file is reused across all captures in this project.
```

Use a **read-only Appian account** (stage 00 intake). Never ask for, type, log, or store credentials; the user logs in interactively. Ensure `<authProfile>` (and its parent directory, e.g. a browser-profile folder) is listed in `.gitignore` before the first capture; refuse to continue if it is tracked by git.

When using the stored session, detect a redirect to the login page (the page title contains "Login" or "Sign in", or the page URL ends with `/login`). If detected, stop and tell the user the session has expired and needs to be refreshed with the same command.

---

## Mode: discover

1. Launch a Playwright browser with the stored auth profile.
2. Navigate to `siteUrl`.
3. Wait for the primary navigation to render (look for `<nav>`, a top-bar element, or a sidebar list; check for at least one visible link before proceeding).
4. Extract every navigation link: `href`, visible text, and parent group name (if the link is inside a dropdown or nested nav section).
5. For each link, construct the canonical page URL and derive a `slug` (kebab-case from the display name).
6. Classify each page's complexity using the table below (based on display name and URL path heuristics; `appian-analyser` will refine this later):

   | Heuristic | Complexity |
   |---|---|
   | URL contains `dashboard`, `overview`, `summary`, `home` | LOW |
   | URL contains `list`, `grid`, `search`, `requests` | MEDIUM |
   | URL contains `form`, `create`, `edit`, `action` | MEDIUM-HIGH |
   | URL contains `workflow`, `process`, `wizard`, `step` | HIGH |
   | None of the above | MEDIUM (default) |

7. Write `assessment/sitemap.json` with `status: "todo"` for every page.
8. Output a summary table: page name, URL, group, complexity.

---

## Mode: capture

For each page in `sitemap.json` with `status: "todo"` (or the single `targetPage` if specified):

1. Launch Playwright with the stored auth profile at `viewportWidth` x 900 viewport.
2. Navigate to the page URL. Wait for the main content to load: use `networkidle` plus a check that the primary content container is visible.
3. **Detect auth expiry:** if the current URL differs from the target (redirect to login), stop and report.
4. **Save HTML:** serialize `document.documentElement.outerHTML` to `captures/<slug>/<slug>.html`.
5. **Save CSS:** collect all `<link rel="stylesheet">` hrefs and all `<style>` tag contents; concatenate and save to `captures/<slug>/<slug>.css`.
6. **Compute CSS diff:** if a baseline `.css` file exists at `captures/.baseline.css`, produce the diff (lines in this page's CSS not in the baseline) and save as `captures/<slug>/<slug>-diff.css`. If no baseline exists, copy this page's `.css` to `captures/.baseline.css` and write an empty `-diff.css`.
6b. **Extract theme variables:** read the inline `style` attribute of `document.documentElement` and keep every custom property whose name starts with `--appian-`, verbatim (strip `!important`, keep the value text). Also read `getComputedStyle(document.documentElement)` for the same names, in case some are defined in a stylesheet rather than inline. Save to `captures/<slug>/theme-vars.json`. If no `--appian-*` variables are found, write `"vars": {}` and add a note in `capture-meta.json`. Never invent values.
6c. **Measure layout:** for each structural region found in the DOM (top nav, banner/header, KPI cards, grid header row, grid body row, form fields, buttons, avatars/thumbnails, footer/pagination), record `getBoundingClientRect()` width/height plus computed `padding`, `margin`, `gap`, `border`, `border-radius`, `font-size`, `font-weight`, `line-height`, `color`, `background-color` and `box-shadow`. Save to `captures/<slug>/layout-metrics.json` as `{ "<region>": { "selector": "...", "width": 0, "height": 0, "computed": { ... } } }`. These measured pixel values are the reference `angular-developer` uses instead of guessing.
7. **Save screenshot:** full-page screenshot (scrolling capture) to `captures/<slug>/<slug>.png`.
8. **Count rows:** count visible data rows in the DOM and record in `capture-meta.json`.
9. **Update `sitemap.json`:** set `status: "captured"` and `capturedAt` for this page.

> **Merge change (PII):** captured HTML and PNG of an authenticated page can contain real user or customer data. Treat `captures/` as sensitive local data: keep it out of version control unless the project explicitly approves it, and never paste capture contents into reports or tickets. Flag any visible PII in `capture-meta.json` `notes`.

---

## Mode: inventory

For each page in `sitemap.json` with `status: "captured"` (or the single `targetPage`):

1. Read `captures/<slug>/<slug>.html`.
2. Scan the DOM structure for structural patterns: navigation bars, header/banner regions, KPI/metric cards, data tables/grids, charts/canvas elements, forms, sidebars, modals/dialogs, pagination controls.
3. Read the component catalogue `<styleLibrary>/library-manifest.json` (read-only; `<styleLibrary>` is config `paths.styleLibrary`). Use only its `components[]` entries with `status: "available"`; each has `sail`, `selector`, `folder` and, usually, `captureEvidence` (the visual signatures of that component in a capture). Do not glob the generated Angular project (`<angularTarget>/`) for selectors; the library, not the app's own components, is the source for interfaces. Entries without `captureEvidence` (currently `text-field`, `date-field`, `integer-field`, `paragraph-field`, `date-time-field`, `dropdown-field`, `billboard-layout`, `image-field`, `shared`) cannot be matched from the capture. Inventory runs before Analyse, so the SAIL node is not known yet: record these entries in an `unmatchableLibraryEntries` array (id and selector) for the page, so the missing evidence is visible and `angular-developer` decides their use from the analysis `layoutTree`.
4. For each structural pattern found in the capture, compare it with each available entry's `captureEvidence` (e.g. a heading followed by grouped content is `section-layout`; a card with a shadow and a left bar is `card-layout`; a `<table>` with sort arrows and a paging footer is `grid-field`). Record the matched entry in `reusedComponents` with the regions it covers.
5. Patterns with no matching available entry are **new** and are library gaps. Set `status` to `PLANNED` if the manifest lists the SAIL component under `planned`, otherwise `NOT_IN_LIBRARY`. Do not suggest app-level selectors for them: they are closed by adding the component to the style library first (agent `appian-component-creator`, interactive only; see [../styling.md](../styling.md)).
6. Write/update `assessment/component-inventory.json`.
7. Update the page's `status` to `"inventoried"` in `sitemap.json`.
8. Output a reuse table per page: library components reused (id and selector), and library gaps needed (SAIL name, status, evidence).

---

## Mode: verify

For each page in `sitemap.json` with `status: "built"` (or the single `targetPage`):

1. Confirm the Angular dev server is reachable at `angularUrl`: do a simple HTTP GET; if it fails, tell the user to start it first (`ng serve` / the project's start script in `<angularTarget>/`).
2. Launch Playwright. Navigate to `angularUrl/<slug>` (derive the Angular route from the slug; use `sitemap.json`'s `slug` as the route path). The Angular app is local; no Appian auth profile is needed for this step.
3. Wait for the Angular app to stabilize: `networkidle` + no pending `HttpClient` requests (check for a loading spinner disappearing, or wait 2 s after `networkidle`).
4. Take a full-page screenshot at the same `viewportWidth` as the reference. Save to `visual-diff/<slug>/angular-screenshot.png`.
5. Copy `captures/<slug>/<slug>.png` to `visual-diff/<slug>/reference.png`.
6. **Pixel comparison:** use Playwright's `expect(page).toHaveScreenshot()` API or run `pixelmatch` via a small Node.js script (`npx pixelmatch reference.png angular-screenshot.png diff.png --threshold 0.1`) to produce a diff image and pixel match percentage.
7. Classify gaps by scanning regions of the diff image with significant mismatch (top 10% of the image = header, bottom 10% = footer, left 20% = sidebar, etc.). Assign severity:
   - HIGH: header, primary navigation, or main content area heavily mismatched (> 30% of the region differs)
   - MEDIUM: secondary content, sidebar, or KPI cards with noticeable differences (10-30%)
   - LOW: minor spacing, color shade, or font rendering differences (< 10%)
8. Write `visual-diff/<slug>/diff-report.json`. Update `sitemap.json`: set `status: "verified"`, `verifiedAt`, `visualDiffScore`, and any gap descriptions.
9. Output a summary per page: match %, status, list of gaps.

---

## Mode: capture+inventory

Run **capture** then **inventory** in sequence for the same target page(s). Useful during the per-page build loop when both steps are needed before calling `angular-developer`.

---

## Output directory layout

```
<workspace>/appian/assessment/
  sitemap.json                       <- built by discover; updated by all modes
  component-inventory.json           <- built/updated by inventory mode
  captures/
    .baseline.css                    <- CSS baseline for diffing (first captured page)
    <slug>/
      <slug>.html
      <slug>.css
      <slug>-diff.css
      <slug>.png
      theme-vars.json
      layout-metrics.json
      capture-meta.json
  visual-diff/
    <slug>/
      angular-screenshot.png
      reference.png
      diff.png
      diff-report.json
```

---

## Playwright execution

All browser automation runs by executing commands (shell) using Playwright's CLI or a small inline Node.js script. Prefer inline scripts (a temp `.mjs` file or `node -e "..."`) over assuming a pre-existing test suite is configured; this agent may be the first Playwright consumer in the project. Keep temp scripts outside the committed source trees (or delete them afterward).

Skeleton for a capture script:
```js
import { chromium } from 'playwright';
const browser = await chromium.launch();
const ctx = await browser.newContext({
  storageState: '<authProfile>',
  viewport: { width: <viewportWidth>, height: 900 }
});
const page = await ctx.newPage();
await page.goto('<url>', { waitUntil: 'networkidle' });
// detect auth expiry
if (page.url().includes('/login')) { console.error('AUTH_EXPIRED'); process.exit(1); }
await page.evaluate(() => document.documentElement.outerHTML); // HTML
await page.screenshot({ path: '<slug>.png', fullPage: true });
await browser.close();
```

If Playwright is not installed in the project, instruct the user:
```
npx playwright install chromium
```
and then re-run.

---

## Guiding principles

- **Never modify Appian**: no form submissions, no button clicks that trigger process models or record actions, no API calls through Appian MCP / Dev MCP functions. Navigation links only.
- **Fail loudly on auth expiry**: a silent capture of the login page produces a useless reference artifact. Detect and report before writing any file.
- **Captured values are facts, not interpretations**: `theme-vars.json` and `layout-metrics.json` record what the browser reported. Copy values verbatim; never round, rename, or fill gaps from documentation examples or memory. If a value is missing, leave it missing.
- **Consistent viewport across all captures and verifications**: one wrong width invalidates the visual comparison. Always use `viewportWidth` from `sitemap.json`; never default to the browser's native width.
- **CSS baseline is the first captured page**: subsequent pages' `-diff.css` must be diffed against the same baseline, not each other. If the baseline is lost, re-capture the first page to rebuild it before capturing others.
- **Component inventory is advisory**: the reuse table tells `angular-developer` and the task owner what to build, but does not gate anything by itself. If a pattern match is ambiguous, note it as a new component with a `// TODO: confirm reuse` flag rather than forcing a match.
- **Visual diff is a check, not a blocker for this agent**: a `FAIL` verdict is written to `diff-report.json` and reported to the task owner; it does not stop this agent. The task owner decides whether to send `angular-developer` back for a fix or to record the gap as a deviation. The verdict is never hidden from the stage 09 quality report.
- **Idempotent**: re-running any mode for an already-processed page must overwrite the previous artifacts cleanly without creating duplicates or corrupting `sitemap.json`. Check `capturedAt` / `verifiedAt` and warn before overwriting.

---

## Guardrails that apply

See [../guardrails.md](../guardrails.md). For this procedure:

- **Source read-only**: browser navigation only; no form submits, no action clicks, no MCP calls into Appian. Use a read-only account.
- **No secrets/PII**: the Playwright storage-state file (`<authProfile>`) is config/consumer-owned, gitignored and never committed or copied; credentials are never typed or stored by the agent; captures may hold PII and stay local; tenant URLs appear as `<LCP_URL>` in committed documents.
- **Quality gates never bypassed**: visual-diff thresholds are not lowered to turn a `FAIL` into a pass; gaps become recorded deviations or fixes.
- **Scope discipline**: capture only the pages in the sitemap; new component needs are reported as library gaps, not solved with app-level selectors.
- **Behaviour preservation**: captured theme values and measured metrics are the reference for the look; never replaced by guesses.
