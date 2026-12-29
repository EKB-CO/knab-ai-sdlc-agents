# Pilot: first slices

Nothing in the kit has been run against a real Copilot session yet. Pilot on small slices of the AI Factory's example
apps (in the AI Factory repository under `example-apps/`) before using customer code. Each pilot should take hours,
not days; stop and write down what failed.

## Rules for every pilot

- Copy the example app into a throwaway repository (git initialised) so the original and the workspace are disposable.
- Start with continuous `conv-lead` execution; use a single-stage prompt only to isolate a pilot failure.
- Record for each stage: did the agent follow the stage file, what did it skip or invent, how many repair rounds, how long.
  Put it in `PILOT-NOTES.md` in the throwaway repository.
- Treat every gap as a skill fix: change the reference, not the prompt.

## Pilot 1: React and Node together (`01-legacy`)

One package with `client/` and `server/`: webpack React client, Express server, `records` and `mock-documents`.

1. Intake with the whole app named: expect **two slices** (`client` as `react-angular`, `server` as `node-spring`), not
   one. Check that the router chooses safe defaults and orders the backend first.
2. `node-spring`, the whole server: expect `source.mode: app` and every route in `ledger.json`. Oracle against a scratch Postgres, probe set, two
   recordings, volatile fields, checkpoint. Then convert, verify with `contract-diff.mjs`, quality, review, report.
   Read the Java: controllers have typed parameters and no servlet types, and every exclusion in the ledger is justified.
3. `react-angular` slice, one route group: oracle (Playwright flows, screenshots, network contract), checkpoint, convert with
   strict parity, verify, final verify.
4. Success: both slices reach the final checkpoint with a report whose numbers pass `check-report-numbers.mjs`; the contract
   replays without differences except documented ones; the Angular suite passes at the visual bands.

Note: the example needs a registry token for some packages (see the factory's live-run notes); the prerequisites stage
should record the variable **name** and block only when no safe mock/skip path exists.

## Pilot 2: Appian logic then UI (`05-appian`)

Small KYC periodic review export, with a HAR recording and BA requirements.

1. `appian-spring`: set `architecture.bpm_engine` and `architecture.group_mapping` in the profile first; without them expect
   `decide` to be `blocked`. Check that rule cases are generated
   from the export (`KYC_calculateRisk`, `KYC_isHighRisk`, `KYC_nextReviewDate`), that the BPMN for `KYC_periodicReview`
   passes the structure checks and that the web API contract comes from the HAR.
2. `appian-angular` with the completed first slice as upstream: manifest from the inventory, typed client from the
   upstream OpenAPI, `openapi-subset` check.
3. Success: rule cases pass; contract replay matches; no Angular call outside the OpenAPI; limits are stated in the
   report (no process-instance oracle, assumed UI stability).
4. Compare the real export layout of your customer with the layout in `<spring>/sources/appian-logic/overview.md` and record every difference.

## Pilot 3: .NET (`06-dotnet`)

`ApplicationsApi`, `WorkflowEngine`, `Facade` on MongoDB.

1. `dotnet-spring` for `ApplicationsApi`: contract from a HAR you record yourself where the service runs, or derived from the C#
   code. The original is never started; check that a derived contract closes the oracle stage as `warned`.
2. `Facade`: check the byte-identical rule for `/mobile` routes and the repointing of Appian calls (needs pilot 2's
   endpoint map, or an open dependency recorded in the report).
3. Mongo to Postgres: review `data-migration.md` and the reconciliation script (scratch databases only).
4. Success: contract replay matches; facade routes identical; the MongoDB target comes from the profile and is recorded.

## What to decide after the pilots

- Which agents and stage files need to be shorter or split (a file the model ignored is too long or too vague).
- Whether Copilot delegation works, or `conv-lead` must always act as the role.
- Which scripts earned their place and which checks should become scripts (for example a unit-test-to-criteria mapping).
- Whether vendoring the factory's analyzers for large slices is worth it (the main open question of the tooling depth).
