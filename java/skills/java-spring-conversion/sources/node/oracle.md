# Node oracle: the recorded HTTP contract

File format, recording twice, volatile fields and comparison: `<skill>/references/contract-compare.md`.
This page is how to produce the probes.

## Environment

1. Scratch Postgres loaded with the schema and seed (`oracle/schema.md`), converted to a **template database** so
   every reset is a copy: `CREATE DATABASE run1 TEMPLATE app_template`.
2. Install and start the Node app with its own package manager (`npm start` or another `start:*` script; override in
   `oracle/environment.md`) on a free port against the scratch database. Every env var it reads gets its literal
   default or a probe value; the Java app later gets the same environment.

## Probe set

Generate from the inventory and real rows:

- **Per resource**: create (valid body from the validation schema, DTO or table columns; unique values; real foreign
  keys); empty body; duplicate on unique columns; list; filters with a real search term and a no-match term; an
  existing id; a missing id; a malformed id; the item created earlier; update; update of a missing item; invalid enum
  value; delete of a missing item; delete of the created item; read of the deleted item.
- **Per protected route**: one request without credentials (header and env var from the middleware).
- **Catch-all**: a request to an unknown path when the app has a not-found handler.
- **By hand**: extra probes in `oracle/probes.yaml` (`probes: [{id, method, path, body, headers, query}]`).

Run every probe in a fixed order. Write the first run to `oracle/recording-1.json`. Reset the database from the
template, run the same probes again, write `oracle/recording-2.json`. Derive `volatile.json`, merge into
`oracle/contract.json` (see contract-compare). List the volatile fields with a reason each in the
checkpoint.

## Side effects

For writing probes also record the expected effect on the database (rows created, changed, deleted: table and key
columns), so integration tests and the review can check them. Write them to `oracle/side-effects.md`.

## Quality baseline

Existing tests (Jest or Vitest with supertest): assess and run per `<skill>/stages/04-oracle.md`; translate intent to JUnit 5 and
MockMvc later. Coverage baseline with the runner's coverage or `c8 node --test`.

## Gate

Probe list per resource, recorded pairs, volatile fields, schema source, environment, side effects, floor gaps (every
endpoint recorded; each writing endpoint both accepting and rejecting).
