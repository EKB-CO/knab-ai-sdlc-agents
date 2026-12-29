# Recording and replaying HTTP with scripts

For backend slices. Python 3.9 or newer and Node, no other packages. Commands start from the repository root and get a
free port in `$PORT`; `{port}` in a command is replaced too. `<slice>` below is `.conversion/<slice>`.

| Original | Record | Compare |
|---|---|---|
| can be started here (Node) | `replay.py record`: scenarios, a fresh server for each | `replay.py compare` |
| can be started, but you already have a probe list | `replay.py contract --of source` | `contract-diff.mjs compare` |
| never started here (Appian, .NET) | [external recording](external-recording.md); .NET without one: `<spring>/sources/dotnet/oracle.md` | `replay.py contract --of target`, then `contract-diff.mjs compare` |

## Scenarios

`oracle/scenarios/<name>.json` holds `{"steps": [...]}`. Every scenario starts on a fresh server, so its order of
requests is its state. Turn the probe set of `<spring>/sources/<source>/oracle.md` into scenarios, one per resource or rule.

```json
{ "steps": [
  { "tag": "core", "method": "POST", "path": "/items", "json": { "name": "pen" }, "note": "valid create" },
  { "tag": "core", "method": "GET", "path": "/items/1", "headers": [["Authorization", "Bearer ${PROBE_TOKEN}"]] },
  { "tag": "edge", "method": "POST", "path": "/items", "body": "{bad" },
  { "tag": "core", "parallel": [{ "count": 5, "method": "POST", "path": "/orders", "json": { "item": 1 } }] }
] }
```

`oracle/normalization.json` names what may differ: `ignore_json_paths`, `ignore_headers`, `wire_headers` and
`timestamps` (`{"createdAt": "<regex>"}`: masked only when well-formed and current). Never add an entry to hide a real
difference. All step fields: `python3 <skill>/scripts/replay.py --help`.

## Oracle stage

```sh
python3 <skill>/scripts/replay.py record <slice> --of source --cmd "<start original>" --out oracle/baseline
python3 <skill>/scripts/replay.py record <slice> --of source --cmd "<start original>" --out oracle/rerun
python3 <skill>/scripts/replay.py compare <slice> --candidate oracle/rerun --into oracle
python3 <skill>/scripts/deep_test.py coverage <slice> --source-cmd "<start original>"
python3 <skill>/scripts/deep_test.py mutants <slice> --source-cmd "<start original from {source}>"
```

The rerun must match: a difference is a value to normalize or an unstable scenario. `coverage` and `mutants` work for
JavaScript and TypeScript originals; each finding is a missing scenario or a reason in `oracle/baseline.md`.

With a database, add `--reset "<command>"` (`--source-reset` for `deep_test.py`): it runs before every start and restores
the scratch database from its template. Never point it at a real database.

## Verify and final verify

```sh
python3 <skill>/scripts/replay.py build <slice>
python3 <skill>/scripts/replay.py record <slice> --of target --cmd "java -jar <jar>" --out verify/run-1
python3 <skill>/scripts/replay.py compare <slice> --candidate verify/run-1 --into verify
python3 <skill>/scripts/deep_test.py probe <slice> --source-cmd "..." --target-cmd "..." --get /items --post /items --json '{"name":"a"}'
python3 <skill>/scripts/deep_test.py fuzz <slice> --source-cmd "..." --target-cmd "..."
```

For fuzzing copy `templates/fuzz_gen.py` to `oracle/fuzz_gen.py` and adapt it to every endpoint of the slice. In final
verify use `--into final` and new `--out` names. `build` runs `./gradlew clean bootJar` in the target folder; a jar of
older code is refused.

From a contract file:

```sh
python3 <skill>/scripts/replay.py contract <slice> --of target --cmd "java -jar <jar>" --out verify/replay/replay-1.json --header 'Authorization: Bearer ${PROBE_TOKEN}'
node <skill>/scripts/contract-diff.mjs compare <slice>/oracle/contract.json <slice>/verify/replay/replay-1.json --out <slice>/verify/diff.json
```

Quote `${NAME}` in single quotes in a shell: the script reads the environment itself, so the value does not reach logs.

## Evidence that `conv-state.mjs` checks

Every `*.json` directly in `verify/` or `final/` with a `failures` or `differences` list is a result. It needs the
`target_digest` of the code it tested; the scripts write it. For a browser suite write `verify/result.json` yourself:

```json
{ "target_digest": "<node <skill>/scripts/target-digest.mjs <target folder>>", "failures": [{ "id": "cart: remove item" }] }
```

A result for older code must be run again. Each id still in a result needs a line in `decisions.md`:

```md
## Accepted differences

- `items/003`: Spring adds the charset to the content type; clients ignore it
- `cart: remove item`: needs_human, unit u-cart-page, two attempts failed
```

`probe` also saves a `transport` list. It is information for the report and needs no line here.

Accept a difference only when a client cannot be harmed by it, or list it honestly as `needs_human`. Raw recordings and
earlier rounds belong in subfolders (`verify/run-1/`, `verify/rounds/`), which are not checked.

## Limits

Requests are replayed literally: an original that creates random ids needs seeded data for follow-up requests.
WebSockets, streaming and background jobs are not covered. State this in the report.
