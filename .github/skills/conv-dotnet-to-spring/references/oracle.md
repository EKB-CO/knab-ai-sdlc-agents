# .NET oracle

File format, volatile fields and comparison: `conv-verify-triage` `references/contract-compare.md`. Pick the source of
the contract in this order and say which you used.

1. **The original started here.** Run it in a .NET SDK/runtime container (`docker/compose.scratch.yaml` provides
   scratch MongoDB and PostgreSQL; seed with the repo's data scripts or a synthetic fixture). Env vars and config keys
   at their literal defaults or probe values. Then probe like `conv-node-to-spring` `references/oracle.md`, from the
   .NET inventory routes: per resource create, empty body, duplicate, list, filters, existing, missing and malformed
   id, update, delete; one request without credentials per protected route; hand-written probes in
   `oracle/probes.yaml`. Record twice from a reset database state to find volatile fields.
2. **Recordings (HAR) and/or a live non-production service.** Follow
   `conv-quality-oracle` `references/external-recording.md` with `templates/external.yaml`.

## Facade and Appian calls

- Mobile facade routes: record every route, payload field and status code. They are the acceptance test and must stay
  byte-identical (modulo volatile fields).
- Outbound calls to Appian: record them as expectations (path, method, body) so the converted facade can be checked to
  make the same calls; the base URL is a property.

## Data

If the service uses MongoDB, record in `oracle/data.md` the collections, sample document shapes (field presence and
types across a sample), indexes, and which collections other applications still read: **must-stay-compatible**.

## Baseline

Existing xUnit, NUnit or MSTest tests: assess and run per `conv-quality-oracle` (they run with `dotnet test`); coverage
baseline with `dotnet test --collect:"XPlat Code Coverage"` when the tooling exists, otherwise `n/a` with the reason.

## Gate

Contract source and its limits, probe or recording list, volatile fields, facade routes, Appian call expectations, data
notes, floor gaps.
