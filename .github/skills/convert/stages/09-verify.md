# Verify and triage (stage `verify`)

The oracle is read-only here. Evidence goes to `verify/`: the
command, the failing part of the output, and a per-failure table.

## Verify (with repair)

1. **Build the target** from clean: frontend `npm ci` then `npm run build`; backend `./gradlew clean bootJar`
   (or `build -x test` if the oracle stage is the only check wanted). A build failure routes to units by file.
2. **Start it on fresh state** the way the oracle ran the original: scratch database restored from the template
   or reseeded, the original's environment variables and defaults, the same mocks. Frontend: serve the build with
   SPA fallback and proxy API prefixes to the configured backend.
3. **Replay the oracle** on the target.
   - Frontend ([triage](../references/triage.md)): full suite functional checks, screenshots with the visual bands, the
     network contract (same calls, same payloads, order-free, JSON bodies by content), new console errors, and a
     **content check**: headings, buttons, links and inputs per route equal the original's (a lost button fails).
   - Backend ([contract-compare](../references/contract-compare.md)): replay every recorded exchange with the
     scripts of [replay](../references/replay.md). When original and target both start here, also run its `probe` and
     `fuzz` (`gates.differential`); when they cannot (always for .NET and Appian), say so in the report's limits.
     `probe` separates **failures** (what
     the application decides) from **transport** differences (what the framework decides). Copy the transport list
     to the report. Do not repair it, do not route it to a unit, do not mark a unit `needs_human` for it.
4. **Rerun failures once.** Pass on rerun means flaky: record it, do not route it.
5. **Triage and route.** Classify each failure (functional, visual, network, console, flaky) and send it to the unit
   that owns it. Reconvert the owning units with the failure evidence via
   [08-convert](08-convert.md), commit message (if enabled) `verify(<unit>): match the oracle`,
   rebuild, replay again. Round limits: frontends `steps.verify.e2e_fix_rounds` (2), backends `steps.verify.fix_rounds`
   (3), compile repairs `steps.verify.compile_fix_rounds` (2). Failures left after the limit: mark the unit
   `needs_human`, list the evidence, continue.
6. Explain every remaining difference in `decisions.md` under "Accepted differences" (see
   [replay](../references/replay.md)); `needs_human` with the unit is a valid explanation, silence is not.
   Mark `verify` `passed` when everything matches, `warned` when only warn-band visual differences or leftovers on
   `needs_human` units remain, `failed` when a blocking gate (`behaviour`, `contract`, `visual`) still fails.

## Incremental resource check (backend, during convert)

When all units of a resource are `done`: `replay.py build`, `replay.py record` into `verify/<resource>/` and
`replay.py compare`, the last two with `--scenario <name>` for each scenario of that resource, on fresh state. Such a partial
comparison is not saved as evidence. With a `contract.json` instead of scenarios (.NET, Appian): `replay.py contract --of target`
and `contract-diff.mjs compare`, both with output in `verify/<resource>/`; look only at the exchanges of that resource. Give failures one fix round; the rest waits for
the full verify. A resource whose endpoints depend on another one is checked after that one.

## Incremental route check (frontend, during convert)

When all units of a route are `done`, build the app with a routes shell (converted pages lazy-loaded, unconverted
routes absent), run only that route's tests on a fresh stack, and give failures one fix round. Guarded routes are
left to the full verify.

## Sign-in evidence

Status differences on sign-in and protected requests are recorded as: outcome, sanitised path, original status,
converted status, next check. Never store headers, bodies, cookies or credentials.

## Rules

- Never change oracle files to make a check pass; a wrong oracle is raised at the oracle gate with evidence.
- Tolerances come from the profile (`gates.visual`: pass up to 1% differing pixels, warn up to 5%, soft-reject up to
  10%, fail above). Do not widen them.
- Compare volatile fields by type only; note equal instants in another ISO format instead of failing.
