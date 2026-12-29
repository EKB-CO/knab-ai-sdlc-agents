# Oracle gate: contents, floor, changes

## What `gates/oracle.md` must let a reviewer judge

Frontend (React, Appian UI):
- flows covered, in plain language, and the routes each touches;
- the test code (`oracle/suite/`), the screenshots per route and viewport, the recorded network contract;
- stability: runs, which tests were excluded and why;
- floor gaps; open questions with a proposed default.

Backend (Node, .NET, Appian logic):
- the probe list per resource or endpoint and what each proves (valid create, empty body, duplicate, list, filters,
  missing, malformed id, update, delete, no credentials on protected routes);
- the recorded request and response pairs, grouped, with the **volatile** fields (value differs between two
  recordings, so replays compare their type only);
- the scratch database setup (schema source, seed), the environment the original ran with, side effects expected;
- .NET: exchanges per evidence source (`har`, `live`, `code`), and the routes that nobody observed;
- floor gaps; open questions.

Also always (what does not exist for an original that is never started is `n/a`): the working copy path and the exact commands to run the oracle, versions, and the test assessment summary.

## Suite floor

1. Every route (frontend) or endpoint (backend) in scope has a stable test.
2. Every API endpoint the slice's source calls is made at least once.
3. At least one error answer is exercised (4xx or 5xx).
4. Each route with a form has two flows (valid and invalid input); each writing endpoint has an accepting and a
   rejecting case.

Gaps are listed as `suite_floor_gaps` in `oracle/manifest.json`. They warn; they do not block the gate.

## Visual baseline (frontends)

One screenshot per route and viewport (profile `quality.viewports`, default 1440, 768, 375). Mask regions that change
between visits (dates, random ids, avatars): find them by capturing twice with a shifted clock or two reloads and
comparing. Record masks in the manifest.

## Network contract (frontends)

Record, per test, the API calls the page makes (method, path, query, request body) and the status. Comparison later
ignores order, compares JSON bodies by content, and reports calls missing or added.

## Changes

- `changes-requested`: read the reviewer comment, revise (add a flow, remove a flaky test, fix a probe), rerun the
  stability runs, log the change in `oracle/changes.md`, write the checkpoint again as `recorded`.
- A reviewer may edit tests directly; log that edit in `oracle/changes.md` when you next see it.
