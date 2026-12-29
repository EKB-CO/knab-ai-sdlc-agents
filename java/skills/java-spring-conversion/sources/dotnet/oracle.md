# .NET oracle

**The original is never started.** Never run `dotnet` (run, build, restore, test) for it, on this machine or in a
container: these projects do not run on macOS or Linux. `replay.py` and `deep_test.py` refuse to start it. The original is
read; only the converted Spring app is built, started and replayed.

The result is `oracle/contract.json` (format, `evidence`, volatile fields and comparison:
`<skill>/references/contract-compare.md`). Take each exchange from the first source that has it, and say which you used:

1. **Recordings (HAR) and/or a live non-production service.** Follow `<skill>/references/external-recording.md` with
   `sources/dotnet/external.yaml`. `evidence.from` is `har` or `live`.
2. **Derived from the C# code**, for every route and case that no recording covers. `evidence.from` is `code`.

A missing recording is not a blocker. With at least one derived exchange the stage closes as `warned`
(`--reason derived-contract`), never `passed`; `conv-state.mjs` checks this.

## Derive from the code

Only `conv-oracle-author` does this, before any conversion. The converter must not define its own expected answers.

1. **Choose the requests** from the inventory's routes. Per resource, as far as the code has the case: valid create,
   empty body, each invalid field, duplicate, list, filters, existing, missing and malformed id, update, delete; one
   request without credentials per protected route.
2. **Follow each request through the code** in the order ASP.NET Core runs it: middleware in `Program.cs`, routing and
   route constraints, authentication and authorization, model binding, automatic model validation (`[ApiController]`),
   filters, the action, services and data access, exception handling, serialization.
3. **Write the exact answer**: status, body, and the headers the application sets. Check the settings that change JSON:
   naming policy, null handling, enum converters, date formats, `ProblemDetails` configuration, custom converters.
4. **Prefer values that existing tests assert** over your own reading. When test and code disagree, record an open
   question and follow the code.
5. **Cite it.** `evidence.refs` names every file and line that decides the answer:
   `["Controllers/OrdersController.cs:42", "Validators/OrderValidator.cs:17"]`.
6. **Do not guess.** When the code does not settle a value (a library default you cannot confirm, a stored procedure, a
   remote answer), leave the exchange out, set `not_recorded` with the reason in the ledger and list it as an open question.
7. **Volatile fields**: generated ids, timestamps, trace ids and tokens. There is no second recording to find them, so
   mark them from the code and say they are unverified.
8. **Check it once more**: read the code again for each exchange, without looking at your first answer, and compare.

Write the exchanges in an order that works on one fresh server: create before read, update and delete.

## Facade and Appian calls

- Mobile facade routes: every route, payload field and status code is in the contract. They are the acceptance test and
  must stay byte-identical (modulo volatile fields). A derived facade exchange is an open risk in the checkpoint: ask for
  a recording of these routes first.
- Outbound calls to Appian: record them as expectations (path, method, body) so the converted facade can be checked to
  make the same calls; the base URL is a property.

## Data

- Schema: from SQL scripts, EF Core migrations or the model configuration, read as text. Seed: the repository's data
  scripts or a small synthetic fixture. The converted app is replayed on it, and the derived answers must fit it.
- MongoDB: record in `oracle/data.md` the collections, document shapes (from the models, or a sample if supplied),
  indexes, and which collections other applications still read: **must-stay-compatible**.

## Baseline

Existing xUnit, NUnit or MSTest tests are **read, never run**. Classify them with `<skill>/references/test-assessment.md`; the
ones marked `port` become JUnit tests. In `oracle/baseline.md` the test results and coverage are `n/a` (`not run: .NET original`).

## Gate

Exchanges per source (`har`, `live`, `code`) and their limits, routes without any observed exchange, volatile fields,
facade routes, Appian call expectations, data notes, open questions, floor gaps.
