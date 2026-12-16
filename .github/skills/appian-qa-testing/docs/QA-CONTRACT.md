# Appian QA contract v1

The BA S8 release is the test basis. QA reads `apps/<APP>/handoff.json` and the
referenced story index and Markdown, inventory and Known Issue registry. An
explicit BA release confirmation is required: `verification.passed` alone does
not prove S7/S8 approval. Only `ready` stories are eligible; list draft stories
as gaps. Keep the BA tree read-only. Reuse the installed `appian-ba-analysis`
skill's `tools/ba_state.py` in the app's QA directory; do not share a BA lock.

## Files and ownership

- `<PROJECT>/qa/`: shared TypeScript runner, profiles and shared steps; scaffold once.
  `environments/<APP>.json` holds the approved alias and origin per system and is
  not part of the suite fingerprint.
- `<PROJECT>/apps/<APP>/qa/scenarios.json`: scenario catalog, owned by design.
- `features/<APP>.feature` and `steps/`: generated Gherkin and app-specific
  automation, respectively, in the app QA directory. Never patch generated features.
- `verification/`: independent review findings, loop state, seeded sample and QA
  approval tied to the exact catalog and BA input fingerprint.
- `runs/<RUN-ID>/`: private raw runner outputs; normalized `run-result.json`,
  reviewed `analysis.json`, sanitized execution report and optional
  `reconciliation-request.json`. A rerun gets a new directory.
- `automation/`: independent automation `review.json` (round, findings) and the
  human `approval.json` tied to the suite fingerprint; runs are refused without it.
  A `fixed` finding needs a `verification` note from the reviewer or it is
  treated as open. Reviewers may record non-blocking `limitations` in a list
  at the top level; QA sees these and the verification notes before approval.
- `reports/`: traceability matrix, status and completion reports.
- `qa/handoff.json` (inside the app): links to QA outputs and outstanding gaps,
  no change to the BA handoff.

## Human review

Copilot presents readable evidence with `qa.py review` and records an explicit
human decision with `qa.py approve` for scenarios, automation or an Appian
reference. The tool computes hashes and rejects approval if the reviewed
evidence changed. Existing approval file formats still apply. Approval does
not grant authorization to run tests or accept the migration.

## Catalog and verification

`scenarios.json` is `{ "schemaVersion": 1, "application": "APP", "basis": "<sha256>",
"scenarios": [...] }`. Each row has `id` (`SC-<APP>-NNNN`), `title`, `storyIds`,
`inventoryIds`, `knownIssueIds` (possibly empty), `kind` (`contract` or
`investigate`), `confidence` (`low` or `high`), `actor`, `fixture`,
and `steps` (nonempty string arrays under `Given`, `When`, `Then`). Evidence is
the story and its inventory references; an investigator documents an observable,
not an invented expected outcome. Use the same business wording on both systems.
The renderer emits tags for scenario, story, inventory and issue IDs and the kind.
Only contracts are executable; investigations appear in reports as gaps.

QG1 needs valid links, independent review and human QA sample approval.
`verification/approval.json` records `catalogHash`, `sampleHash` (SHA-256 of
`verification/sample.json`), `approvedBy`, and booleans
`independentReviewPassed` and `manualSamplePassed`. Review every scenario and
sample all low-confidence cases plus a seeded 1–10% high-confidence sample
stratified by actor and kind. Corrections touch only affected IDs. Any BA basis
or scenario change invalidates approval; stop at the retry limit for human QA.

## Execution and handoff

Use the [execution rules](rules/execution-safety.md). The runner selects exactly
one app and system. Pin a suite fingerprint (catalog, generated features, shared
and app steps, driver, lockfile, fixtures/profile); only the digest is stored
in reports. Never include secrets in suite inputs. Record system, QA environment alias, build, fixture
revision and captured provenance without credentials. Raw Playwright JSON is
local only. Normalize scenario results to `PASS`, `FAIL`, `BLOCKED`, `NOT_RUN`
or `OBSERVED`; static evidence and investigations never count as a run pass.
Retries and skipped or missing tests are not silent passes.

For comparison, QA explicitly selects a full green Appian run for the same
suite, fixture revision and scenario set, with no pending discrepancies. That
approved reference pins the diagram's "frozen" test suite (its fingerprint); it
is not the strategy's QG2 App Gate. Comparison classes are Match (including
matching approved legacy behavior), Platform difference (reviewed, with exact
scenario and approved difference ID), Migration defect (QA-confirmed behavioral
mismatch), and Unresolved (e.g. data, automation, blocked or untriaged). Matching
pass results prove only the explicitly asserted business behavior. Visual review
and performance evidence are separate.

The profile's `platformDifferences` is keyed by `differenceId`, each entry
`{ "scenarioId": "SC-<APP>-NNNN", "approvedBy": "<name>", "reason": "..." }`.
`runs/<id>/analysis.json` is `{ "cases": { "<scenario-id>": { "kind", "reviewedBy",
"evidence", ... } } }`; kinds and extra fields are in `agents/execution.md`.

QA sends a file to BA only for a source story/system discrepancy: include
scenario ID, story IDs, inventory IDs, relevant KI IDs, and a sanitized summary
of expected vs observed plus evidence reference. BA owns reconciliation,
`findings.json`, story and registry changes and SME decisions. QA reruns only
after receiving the relevant fix/re-release. Never publish or mutate a tracker.

Traceability distinguishes design and execution, with rule/path coverage based
on the agreed eligible inventory denominator (report gaps and exclusions).
Do not treat passing cases as project acceptance or automatically sign QG2–QG4.
