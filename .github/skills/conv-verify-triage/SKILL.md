---
name: conv-verify-triage
description: Replay the approved oracle (browser suite or recorded HTTP contract) against the converted target, triage every failure to the unit that owns it, repair within bounded rounds, then do the final verification without repair. Use for the verify and final-verify stages and for per-route incremental checks.
---

# Verify and triage

Stages `verify` and `final-verify`. The oracle is read-only here. Evidence goes to `verify/` and `final/`: the
command, the failing part of the output, and a per-failure table.

## Verify (with repair)

1. **Build the target** from clean: frontend `npm ci` then `npm run build`; backend `./gradlew clean bootJar`
   (or `build -x test` if the oracle stage is the only check wanted). A build failure routes to units by file.
2. **Start it on fresh state** the way the oracle ran the original: scratch database restored from the template
   or reseeded, the original's environment variables and defaults, the same mocks. Frontend: serve the build with
   SPA fallback and proxy API prefixes to the configured backend.
3. **Replay the oracle** on the target.
   - Frontend ([triage](references/triage.md)): full suite functional checks, screenshots with the visual bands, the
     network contract (same calls, same payloads, order-free, JSON bodies by content), new console errors, and a
     **content check**: headings, buttons, links and inputs per route equal the original's (a lost button fails).
   - Backend ([contract-compare](references/contract-compare.md)): replay every recorded exchange in order, then
     `node <this skill>/scripts/contract-diff.mjs compare <recorded> <replayed>`.
4. **Rerun failures once.** Pass on rerun means flaky: record it, do not route it.
5. **Triage and route.** Classify each failure (functional, visual, network, console, flaky) and send it to the unit
   that owns it. Reconvert the owning units with the failure evidence via
   [conv-convert-loop](../conv-convert-loop/SKILL.md), commit message (if enabled) `verify(<unit>): match the oracle`,
   rebuild, replay again. Round limits: frontends `steps.verify.e2e_fix_rounds` (2), backends `steps.verify.fix_rounds`
   (3), compile repairs `steps.verify.compile_fix_rounds` (2). Failures left after the limit: mark the unit
   `needs_human`, list the evidence, continue.
6. Mark `verify` `passed` when everything matches, `warned` when only warn-band visual differences or leftovers on
   `needs_human` units remain, `failed` when a blocking gate (`behaviour`, `contract`, `visual`) still fails.

## Incremental route check (frontend, during convert)

When all units of a route are `done`, build the app with a routes shell (converted pages lazy-loaded, unconverted
routes absent), run only that route's tests on a fresh stack, and give failures one fix round. Guarded routes are
left to the full verify.

## Final verify (no repair)

After review and unit tests: build the last state of the target, replay the oracle once, **change nothing**. Record
the result in `final/result.md` with the build and suite logs trimmed to failures. This result is what the report
claims about behaviour. With a finished frontend and backend slice of the same application also serve the converted
Angular against the converted Spring jar and run the suite recorded on the original frontend; record
`combined` as `passed`, `failed` (needs human) or `skipped` with a reason (`no-partner`, `not-built`).

## Sign-in evidence

Status differences on sign-in and protected requests are recorded as: outcome, sanitised path, original status,
converted status, next check. Never store headers, bodies, cookies or credentials.

## Rules

- Never change oracle files to make a check pass; a wrong oracle is raised at the oracle gate with evidence.
- Tolerances come from the profile (`gates.visual`: pass up to 1% differing pixels, warn up to 5%, soft-reject up to
  10%, fail above). Do not widen them.
- Compare volatile fields by type only; note equal instants in another ISO format instead of failing.
