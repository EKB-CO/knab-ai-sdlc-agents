# Appian UI oracle

Appian is never started here, so there is no running original to capture flows from. The oracle is weaker than for
React and the gate says so.

## Suite manifest from the inventory

Write `oracle/manifest.json` with one entry per route the converted app must provide, derived from the inventory:

- Per site page: route `/<site url stub>/<kebab page name>`, id `route:<stub>/<page>`.
- Per interface: route `/interfaces/<kebab interface name>`, id `route:interface:<name>`.
- Per user-task form: route `/tasks/<kebab interface name>`, id `route:task:<name>`.

Each entry: `route`, `kind: route`, `stability: assumed` (never observed), `source` (the Appian object). Add masks later if a
live capture exists.

From the manifest, write route checks: the page renders, the labels, required markers, buttons and validation messages
the SAIL definition declares are present. Derive these from the SAIL, with the object name as evidence.

## Optional live evidence (non-production, user-provided)

If the user provides a sign-in procedure (a script of theirs that stores a browser storage state, credentials in their
environment only), capture screenshots and DOM facts of the original interfaces with Playwright using that storage state.
Selectors come from SAIL labels. Never store the credentials or the storage state in the kit or the slice folder; reference
it by path outside the repository. Without it, say `stability: assumed` and keep the gate's warning.

## Screen recordings

PNG files under `recordings/screens/` (if the repository has them) are listed in the manifest as visual references. They
are references for a reviewer, not pixel baselines.

## Network rule (replaces the network contract)

The converted app may only call endpoints that exist in the OpenAPI of the upstream `appian-spring` slice. Check with
`node <conv-verify-triage>/scripts/contract-diff.mjs openapi-subset <openapi.json> <call logs>`.

## Baseline

Appian has no unit tests to run: baseline coverage is `n/a`. The gate shows the manifest, the SAIL-derived checks, what is
`assumed`, and the upstream OpenAPI used.
