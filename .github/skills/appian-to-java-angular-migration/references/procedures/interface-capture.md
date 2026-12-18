# Interface Capture (slim: reference screenshot + tiered visual verify)

| Procedure card | |
|---|---|
| Stage(s) | 07 implementation (mode `capture`, only for pages tiered `B`; mode `verify`, both tiers, after the Angular build) |
| Role/agent | agent `appian-interface-capture` (run by the task owner in 07) |
| Appian contact | **Browser** only (Playwright with a stored auth session; no Dev MCP, no Appian MCP) |
| Inputs | `mode`, `siteUrl`, `authProfile`, `viewportWidth`, `targetPage`, `verifyTier` (`A` \| `B`, from the task file), optional `angularUrl`, `outputDir` |
| Outputs | `<workspace>/appian/assessment/captures/<slug>/` (Tier B only), `<workspace>/appian/assessment/visual-diff/<slug>/*` |

Role: the **Interface Capture** agent takes a reference screenshot of an Appian page (Tier B
only) and verifies the built Angular route against either that screenshot (Tier B) or the
page's own structure (Tier A). It does **not** discover the sitemap, does not scan the DOM to
find reusable components, and never saves page HTML or CSS: structure and component choice
come from `appian-analyser`'s `layoutTree` (SAIL is the source of truth for what the page is
made of); this agent is the source of truth only for **what the page looks like**, and only
where a tier-B task needs that proof.

Companion docs: [analyse.md](analyse.md), [angular-generation.md](angular-generation.md),
[../pipeline.md](../pipeline.md), [../workspace.md](../workspace.md), [../guardrails.md](../guardrails.md),
[../gates.md](../gates.md), [../styling.md](../styling.md).

## SOURCE ENVIRONMENT - READ-ONLY

> **CRITICAL: NEVER modify the Appian environment.**
> You interact with Appian only through a browser (Playwright). You never call any Appian MCP or Dev MCP functions. You never submit forms, click action buttons, or trigger process models: you navigate and read only.

**Appian contact is limited to this procedure, [discovery.md](discovery.md) (site/page inventory; this
agent no longer walks the nav itself) and [analyse.md](analyse.md).** Verify mode touches only
the local Angular dev server, not Appian.

## Why this is smaller than it used to be

Three jobs this agent previously did are now done elsewhere, from facts that already exist, instead of being re-derived from a second look at the page:

| Dropped job | Replaced by |
|---|---|
| **Discover**: walk the Appian nav to build a sitemap and guess page complexity | `appian-discovery` already inventories every site page/interface and scores complexity (stage 01). No separate sitemap. |
| **Inventory**: scan a captured DOM against the Style Library's `captureEvidence` to guess which components a page reuses | `appian-analyser`'s `layoutTree` already names the exact SAIL component at every node; mapping SAIL name -> manifest `sail` is a deterministic lookup `angular-developer` does directly (see [angular-generation.md](angular-generation.md) "Library-first rule"). It is also complete (9 manifest entries have no `captureEvidence` and could never be matched this way). |
| Saving full page `.html`, concatenated `.css`, a CSS diff and a `.baseline.css` | Never consumed: `angular-generation.md` already forbids copying captured HTML/CSS verbatim. The library owns markup and CSS; only resolved **brand values** matter, and those come from `theme-vars.json` (kept, see below). |
| Per-region `layout-metrics.json` (measured padding/size/typography) | The library's own components already match Appian's default-theme metrics to within 1px (see the Style Library README "fidelity" sections per component). Only a site's brand deviations matter, and those are tokens, already carried by `theme-vars.json`. |

Two jobs remain, both unique to a browser: a reference screenshot (what the page actually
renders as, for pixel comparison) and theme variable extraction (the resolved `--appian-*`
custom properties, which no Dev MCP call exposes). Both now run **once per interface, only
where the verify tier needs them**, not for every page up front at stage 01.

---

## Input you receive

```
mode:        "capture" | "verify"
siteUrl:     Base URL of the Appian page (e.g. <LCP_URL>/suite/sites/<app-name>/page/<slug>)
authProfile: Path to the Playwright browser storage-state file (config value, e.g. <authProfile>)
viewportWidth: Pixel width for all captures and verifications (default: 1440)
targetPage:  slug of the interface, from the plan/task file
verifyTier:  "A" | "B" - set by the planner (stage 06) in the task file; see "Verify tiers" below
angularUrl:  (verify mode) Base URL of the running Angular dev server (e.g. http://localhost:4200)
outputDir:   (optional) Override for <workspace>/appian/assessment/
```

`authProfile` is a **consumer-owned, config-supplied path** (see `../../templates/migration.config.json`). The Playwright storage-state file contains live session cookies: it must be **gitignored and never committed**, and must never be copied into the workspace, artifacts, logs or reports. If `authProfile` does not exist yet, instruct the user to run the authentication setup step before proceeding (see Authentication below).

---

## Verify tiers (decided once, at plan time, never re-decided here)

The stage-06 planner sets `verifyTier` per interface task from `discovery/complexity-matrix.json`
and `assessment/library-coverage.json` (built in `analyse.md`), and writes it into the task
file. This agent and `angular-developer` read the tier; they never choose it.

| Tier | Criterion | What verify checks |
|---|---|---|
| **A** (most pages) | LOW/MEDIUM complexity, zero library gaps for the page, no site-level branding beyond the tokens already in `ssot/design-tokens.json` | Structural only, no Appian screenshot: the Angular route renders, the expected library selectors appear in the order `layoutTree` specifies, each `showWhen` state matches the mock, key text/data from the mock is present. One Angular screenshot is still saved as a local regression baseline, never diffed against Appian. |
| **B** (complex/risky) | HIGH complexity, OR a library gap was closed in this wave for this page, OR the page is a grid/dashboard with branded styling the architect flagged, OR the per-object reviewer requests it | Everything Tier A checks, **plus** a region-level screenshot diff against a captured Appian reference (data rows and timestamps masked), thresholds from `quality.visualDiff`. |

A page never moves from B to A to dodge a `FAIL`; a tier change needs a replan note, not a
threshold edit (see guardrails).

---

## What you produce

### `assessment/captures/<slug>/` - written by **capture** mode, Tier B pages only

```
<slug>.png           <- full-page screenshot at viewportWidth (masked: data rows, timestamps, avatars)
theme-vars.json      <- the --appian-* custom properties found on <html style="...">, verbatim
capture-meta.json    <- { slug, url, capturedAt, viewportWidth, notes }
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

These are Appian's final resolved values and are the only way to obtain them without CSS
Profile API support in the MCP server (see [../styling.md](../styling.md)). Capture these
**once per site/theme**, not once per page: if a `theme-vars.json` already exists for the app
and its `--appian-*` set has not changed, reuse it instead of re-capturing. A per-page
`capture-meta.json` is still written (slug, url, timestamp) even when `theme-vars.json` is
reused, so provenance stays page-accurate.

No `.html`, `.css`, `-diff.css`, `.baseline.css` or `layout-metrics.json` are produced.

---

### `assessment/visual-diff/<slug>/` - written by **verify** mode, both tiers

Tier A:
```
angular-screenshot.png   <- screenshot of the live Angular route (regression baseline only)
verify-report.json        <- { slug, tier: "A", structuralChecks: [...], status: "PASS" | "FAIL" }
```

Tier B, additionally:
```
reference.png             <- copy of captures/<slug>/<slug>.png
diff.png                   <- region-level difference overlay (red = mismatch), masked regions excluded
diff-report.json           <- { slug, tier: "B", score, matchPercent, status, gaps[] }
```

`diff-report.json` (Tier B):
```json
{
  "slug": "<slug>",
  "tier": "B",
  "angularUrl": "<url screenshotted>",
  "score": 0.97,
  "matchPercent": 97,
  "status": "PASS | PASS_WITH_GAPS | FAIL",
  "gaps": [
    { "area": "header | grid | sidebar | form | chart | other", "description": "...", "severity": "LOW | MEDIUM | HIGH" }
  ]
}
```

Thresholds (`quality.visualDiff` in `migration.config.json`, Tier B only):
- `PASS`: >= 95% region match and no HIGH severity gaps
- `PASS_WITH_GAPS`: >= 80% match or has MEDIUM gaps but no HIGH
- `FAIL`: < 80% match or any HIGH severity gap

A `FAIL` is a recorded verdict for stage 09; it is never waved through by editing the
threshold or by quietly reclassifying the page as Tier A.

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

## Mode: capture (Tier B only)

Run only for a page whose task file has `verifyTier: "B"`.

1. Launch Playwright with the stored auth profile at `viewportWidth` x 900 viewport.
2. Navigate to the page URL. Wait for the main content to load: `networkidle` plus a check that the primary content container is visible.
3. **Detect auth expiry:** if the current URL differs from the target (redirect to login), stop and report.
4. **Extract theme variables** (skip if a current `theme-vars.json` already exists for this site, see above): read the inline `style` attribute of `document.documentElement` and keep every custom property whose name starts with `--appian-`, verbatim (strip `!important`, keep the value text); also read `getComputedStyle(document.documentElement)` for the same names. Save to `captures/<slug>/theme-vars.json` (or the shared site-level location, if the project keeps one). Never invent values; if none are found, write `"vars": {}` and note it.
5. **Save screenshot:** full-page screenshot to `captures/<slug>/<slug>.png`, with data rows, timestamps and avatars masked (overlay a solid block, or wait for the mock-equivalent state) so later pixel diffing does not fail on content that was never meant to match.
6. Write `capture-meta.json` ({ slug, url, capturedAt, viewportWidth, notes }); flag any residual visible PII in `notes`.

> **PII:** a page screenshot of an authenticated page can still contain real data even after masking known fields. Treat `captures/` as sensitive local data: keep it out of version control unless the project explicitly approves it, and never paste capture contents into reports or tickets.

---

## Mode: verify

### Tier A (structural, no Appian contact needed beyond the already-known layoutTree)

1. Confirm the Angular dev server is reachable at `angularUrl`; if not, tell the user to start it (`ng serve` / the project's start script in `<angularTarget>/`).
2. Navigate to `angularUrl/<slug>`.
3. Wait for the app to stabilize (`networkidle` + no pending `HttpClient` requests).
4. Read `<workspace>/appian/analysis/<Name>.json` `layoutTree` and confirm, in order, that each top-level library selector it implies (per the Library-first mapping table in [angular-generation.md](angular-generation.md)) is present in the rendered DOM; confirm each node's `showWhen` state matches what the mock would produce; confirm placeholder text for any `UNPARSED`/library-gap node from the mock data is visible if the SAIL marks it always shown.
5. Take one full-page screenshot for the local regression baseline (`visual-diff/<slug>/angular-screenshot.png`); do **not** fetch or compare against an Appian screenshot.
6. Write `verify-report.json`: `{ slug, tier: "A", structuralChecks: [{ check, status: "PASS"|"FAIL", detail }], status: "PASS"|"FAIL" }`. `FAIL` if any structural check fails.

### Tier B (structural + region screenshot diff)

1-4. Same as Tier A steps 1-4.
5. Take a full-page screenshot at the same `viewportWidth` as the reference, same masking as the capture step. Save to `visual-diff/<slug>/angular-screenshot.png`.
6. Copy `captures/<slug>/<slug>.png` to `visual-diff/<slug>/reference.png`.
7. **Region comparison, not whole-page:** split both images into the same structural regions `angular-generation.md` already names (header/nav, KPI/metric row, grid/table body, form area, sidebar, footer), excluding masked areas, and run a pixel diff per region (Playwright's `expect(page).toHaveScreenshot()` or `pixelmatch` per region crop). Aggregate into one overall `matchPercent`/`score`.
8. Classify gaps by region, same severity rule as before: HIGH if header/primary nav/main content differs >30%, MEDIUM for secondary/sidebar/KPI differing 10-30%, LOW under 10%.
9. Write `diff-report.json` as shown above, and `verify-report.json` with `tier: "B"` carrying both the structural checks and the diff verdict; overall `status` is the worse of the two.

Either tier: write the verdict into `<workspace>/appian/progress.json` for this page
(`visualDiffStatus`/`visualDiffScore` for Tier B; `structuralStatus` for Tier A).

---

## Playwright execution

All browser automation runs by invoking the project's own committed scripts under
`<angularTarget>/e2e/tools/` (`capture.mjs`, `verify.mjs`) rather than composing a fresh
Playwright script per call: write them once (first use of this procedure in the project),
then every later call is `node e2e/tools/capture.mjs <slug>` / `node e2e/tools/verify.mjs
<slug> <tier>`, which keeps mask rules and region definitions consistent across pages and
saves the tokens that would otherwise go into regenerating the script text each time. Keep
the scripts themselves out of `<javaTarget>` and never let them touch Appian except through
the stored auth profile for `capture.mjs`.

If Playwright is not installed in the project, instruct the user:
```
npx playwright install chromium
```
and then re-run.

---

## Guiding principles

- **Never modify Appian**: no form submissions, no button clicks that trigger process models or record actions, no API calls through Appian MCP / Dev MCP functions. Navigation links only.
- **Fail loudly on auth expiry**: a silent capture of the login page produces a useless reference artifact. Detect and report before writing any file.
- **Captured values are facts, not interpretations**: `theme-vars.json` records what the browser reported. Copy values verbatim; never round, rename, or fill gaps from documentation examples or memory. If a value is missing, leave it missing.
- **Consistent viewport across all captures and verifications**: one wrong width invalidates the visual comparison. Always use the configured `viewportWidth`; never default to the browser's native width.
- **Capture once per site, not once per page**: `theme-vars.json` is reused across pages unless the `--appian-*` set changes; only the Tier-B screenshot and theme (if stale) need a fresh browser visit.
- **Tiers are set once, by the plan, not re-decided here**: this agent reads `verifyTier`; it never promotes B to A to save time or demotes A to B to be thorough. A tier change goes through replanning.
- **Structure and behaviour are never this agent's job**: they come from `layoutTree`/the analysis JSON. A difference between what SAIL says and what the Appian screenshot shows is `angular-developer`'s conflict to resolve (see "Source of truth for interfaces" in [angular-generation.md](angular-generation.md)), not something this agent reinterprets from the DOM.
- **Visual diff is a check, not a blocker for this agent**: a `FAIL` verdict is written and reported to the task owner; it does not stop this agent. The task owner decides whether to send `angular-developer` back for a fix or to record the gap as a deviation. The verdict is never hidden from the stage 09 quality report.
- **Idempotent**: re-running a mode for an already-processed page overwrites the previous artifacts cleanly without creating duplicates. Check `capturedAt`/`verifiedAt` and warn before overwriting.

---

## Guardrails that apply

See [../guardrails.md](../guardrails.md). For this procedure:

- **Source read-only**: browser navigation only; no form submits, no action clicks, no MCP calls into Appian. Use a read-only account.
- **No secrets/PII**: the Playwright storage-state file (`<authProfile>`) is config/consumer-owned, gitignored and never committed or copied; credentials are never typed or stored by the agent; captures may hold PII even after masking and stay local; tenant URLs appear as `<LCP_URL>` in committed documents.
- **Quality gates never bypassed**: visual-diff thresholds are not lowered to turn a `FAIL` into a pass; a tier is not downgraded to dodge a check; gaps become recorded deviations or fixes.
- **Scope discipline**: capture and verify only in-scope pages at the tier the plan assigned; new component needs are reported as library gaps (via `library-coverage.json`, see `analyse.md`), not solved with app-level selectors.
- **Behaviour preservation**: captured theme values are the reference for the look; never replaced by guesses.
