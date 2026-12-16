# Shared automation

Use only locally saved artifacts and reviewed mappings. In `<PROJECT>/qa`,
use `npm ci`; copy `profiles/example.json` to `profiles/<APP>.json` and fill
approved role, fixture, accessible-name, page and API mapping (relative paths
only). Copy `environments/example.json` to `environments/<APP>.json` with the
approved non-production alias and origin per system; it is outside the suite
fingerprint, so switching environments needs no new review. Never put tokens
or storage state in profiles or environment files. Role entries may be empty (`{}`) for approved anonymous
access or map system to a storage-state environment variable via `storageStateEnv`.
Store only synthetic data under `fixtures` in the profile.

Re-use common steps (`I open`, `I fill … with fixture value …`, `I choose`,
`I see`) as appropriate. For other phrasing, add app-specific TypeScript steps
under `apps/<APP>/qa/steps/`, importing `Given`/`When`/`Then` from the framework's
`src/support/world.ts`. Extend system drivers only against an approved contract;
keep shared assertions business-focused and target-agnostic. Track unavailable
MCP, UI selectors, external dependencies and manual-only scenarios as gaps.
Do not silently skip failed assertions or relax them to make a run green.

For record transitions, prepare a known synthetic request per scenario and
check its exact reference and initial state before acting. Assert the exact
outcome on the same request, not anywhere on the page. The shared
precondition and outcome steps use the scenario's `requestReference` fixture
value and the system's named region in `labels`. See the copyable
[request-transition example](../templates/examples/request-transition.md).
If reliable state or identity is unavailable, report the scenario as blocked
rather than accepting weaker coverage. Keep scenarios independent of test
order; do not rely on a previous scenario to create or clean up data.

Keep selectors and UI mechanics in the driver or an app-local page/component
helper. Prefer roles and labels, then explicitly mapped stable test IDs where
necessary. Keep steps short and focused on one business action or outcome.
Use Playwright's retrying locator assertions for UI state; reserve thrown
errors for missing configuration or fixture prerequisites. Record missing
data as a blocker, not `skip` or an early return. If setup has several
diagnostic checkpoints, name them by business intent without duplicating
the reporting already provided by Gherkin steps.

With `QA_APP=<APP>` and `TARGET=appian` and then `TARGET=java`, run
`npm run typecheck`, `npm run generate` and `npm run list`. Typechecking
includes the selected app's step files. Missing/ambiguous
steps are blockers; listing must enumerate the approved contract scenarios.
Do not execute the suite as part of this stage.

## Review and rework loop

The suite may run only after an independent review and a human approval of the
exact suite fingerprint (`qa.py … automation` reports the state; `results`
refuses runs without `approved`).

1. After the offline checks pass, start `appian-qa-automation-reviewer` in a
   fresh context with the round (1, or `nextRound` from the `automation`
   command). The reviewer writes `apps/<APP>/qa/automation/review.json`;
   never edit that file.
2. `rework`: fix only the open findings named there, rerun the offline
   checks and request the next round. Do not change unrelated code, weaken
   assertions or edit findings yourself. Route `missingVerification` findings
   back to the reviewer for recheck evidence, not automatically to code rework.
   Disagreement goes to the QA human.
3. `escalate` (open findings after the last round, default three, exit 1):
   stop and hand the open findings to the QA human, who decides on a fix,
   raises the limit with `--max-loops` or accepts findings (`acceptedBy`).
4. `awaiting-approval`: show the [automation review](../docs/qa-user-flow.md)
   and record the human's decision with the approval command. Any later change to steps, drivers, profile,
   fixtures, catalog or features changes the fingerprint and needs a new review.

Automation defects found by failure analysis re-enter this loop at step 2 with
the analysis case as the finding.
