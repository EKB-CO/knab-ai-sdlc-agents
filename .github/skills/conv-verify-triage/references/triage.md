# Failure triage (frontends)

| Type | Example | Routed to |
|---|---|---|
| Functional | button does not submit, text missing | the component unit(s) of that route, via test to route to component |
| Visual | spacing or colour differs | the component unit plus its styling context (expected, actual and difference images) |
| Network | wrong endpoint or payload | the API service or store unit whose source calls that path |
| Console | new error in the console | the units whose source calls the failing API path or renders the failing element |
| Flaky | passes on rerun | recorded, not routed |

## Mapping failures to units

1. Test name or route path to the unit(s) with `route` equal to it (`plan.json`).
2. `data-testid` prefix to the component that holds the id.
3. Network and console findings: grep the **source** units for the failing path or message.
4. Several units on one route: start with the leaf unit nearest the failing element.

## Visual bands (share of matching pixels per screenshot)

At least 99% passes (`gates.visual.tolerance`); at least 95% is a warning; at least 90% is soft-rejected; below 90% fails.
With `gates.visual.repair` on, differences go back to the converter with expected, actual and difference images;
screenshots still in the failed band after repairs count against the behaviour check. Compare with the project's
own screenshot tooling (Playwright `toHaveScreenshot` with the stored baselines).

## Content check

Crawl the converted app and compare per route: headings, buttons, links and inputs must equal the original's. Pixel
scores can miss a lost button; content findings fail the check.

## Network contract

Same endpoints, same methods, same query and bodies. Order does not matter; JSON bodies compare by content;
missing and extra calls are findings. For Appian UI the rule is different: the converted app may only call endpoints
present in the converted OpenAPI.

## Evidence table `verify/failures.md`

One row per failure: id, type, test, route, owning unit, round, status (`fixed`, `needs_human`, `flaky`), one-line
cause. Keep the screenshot triplet path for visual failures.
