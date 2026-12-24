# Recorded contract and replay (backends)

## File format (`oracle/contract.json`, replays use the same shape)

```json
{
  "schema": 1,
  "exchanges": [
    {
      "id": "products-create-valid",
      "request": { "method": "POST", "path": "/api/products", "query": "", "headers": { "content-type": "application/json" }, "body": { "name": "Mug", "price": 9.5 } },
      "response": { "status": 201, "content_type": "application/json", "body": { "id": 7, "name": "Mug", "price": 9.5, "createdAt": "2026-01-02T03:04:05.123Z" } }
    }
  ],
  "volatile": [
    { "id": "products-create-valid", "paths": ["$.id", "$.createdAt"] },
    { "paths": ["$.items[*].updatedAt"] }
  ]
}
```

`volatile` entries without `id` apply to every exchange. A response may hold `headers`, and a volatile entry `headers`
(names whose value may differ); without recorded headers they are not compared, which the report must say. Header values that carry credentials are stored as
`${REDACTED}` and never compared.

## Recording

1. Start the original on a **fresh scratch database** (template copy), with every env var it reads at its literal
   default or a probe value. The Java app later gets the same environment.
2. Run the probe set (`<spring>/sources/<source>/oracle.md`) in order and write `oracle/recording-1.json`.
3. Restore the database to the same template state, run the same probes again, write `oracle/recording-2.json`.
4. `node <skill>/scripts/contract-diff.mjs volatile oracle/recording-1.json oracle/recording-2.json --out oracle/volatile.json`
   lists the body paths whose values differ between the two recordings (timestamps, random ids). Review it: a field
   that differs for a business reason is a bug in the probe, not a volatile field.
5. Merge recording 1 and the volatile paths into `oracle/contract.json`.

## Comparing

`node <skill>/scripts/contract-diff.mjs compare oracle/contract.json verify/replay.json --out verify/diff.json`
Exit code 1 when differences exist. Rules: same status; same content type (media type, charset ignored); recorded
response headers present and equal (transport headers ignored, cookies by name and attributes, extra headers noted); same JSON:
field names, values, array order, missing and extra fields are differences; volatile paths compare their JSON type
only; ISO timestamps that denote the same instant in another notation are noted, not failed; non-JSON bodies compare
as text. Only what a scenario records is compared: do not write scenarios about compression, charsets, header limits or
path case unless the source configures them. A differing interaction goes to the unit that owns the route; 401s without credentials to the middleware
unit; error shapes to the global unit.

## Limits to state in the report

File uploads and downloads (non-JSON bodies) are recorded as text; WebSockets and background jobs are not probed.
Parity is measured only for the requests the contract covers.
