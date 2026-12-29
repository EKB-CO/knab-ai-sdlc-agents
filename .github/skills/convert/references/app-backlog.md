# Converting a big application: the queue

A small application is one run. A big one is a queue of slices that share **one target project**.
`logic-ledger.mjs measure` decides, with the limits in the profile's `scope` block.

```text
.conversion/shop/app.json          the backlog: every slice, its files, its dependencies
.conversion/shop/report.md         the report of the whole application, written last
.conversion/shop-base/run.json     a normal slice with its 13 stages and its own report
.conversion/shop-orders/run.json   the next one
```

```json
{
  "schema": 1, "app": "shop", "kind": "node-spring",
  "source": { "repo_root": ".", "path": "apps/shop" }, "target": { "path": "services/shop-java" },
  "slices": [
    { "id": "shop-base", "scope": ["src/app.js", "src/db.js", "src/errors.js", "src/schema.sql"], "depends_on": [], "why": "schema, errors and configuration that all others use" },
    { "id": "shop-orders", "scope": ["src/routes/orders.js", "src/services/orders.js"], "depends_on": ["shop-base"], "why": "order life cycle" }
  ],
  "left_out": [{ "file": "src/reset.js", "reason": "developer tool that empties the database" }]
}
```

## Steps

1. `node <skill>/scripts/app-backlog.mjs init .conversion/<app> --kind <kind> --source <path> --target <path>`.
2. Fill `slices`. First slice: what the others share (schema and entities, errors, configuration, security). Then one per
   resource with the services only it uses, 5 to 15 endpoints each, dependencies first. **Every source file is in a slice's
   `scope`** or in `left_out` with a reason; files that answer requests or run jobs cannot be left out.
   `app-backlog.mjs check .conversion/<app>` prints what is missing.
3. Repeat: `node <skill>/scripts/conv-state.mjs next .conversion/<app>` names the slice and stage. For a new slice run
   `app-backlog.mjs start .conversion/<app> <slice>` and then do the stages as usual, starting with
   [intake](../stages/01-intake.md) from step 6 on. Finish a slice before you start the next one.
4. `app-verify`: later slices change shared code, so replay the final verify of **every** slice on the finished target
   ([12-final-verify](../stages/12-final-verify.md)) until `next` no longer lists one. A difference goes back to the slice that owns
   it: `conv-state.mjs reset .conversion/<slice> --to convert`.
5. `app-report`: write `.conversion/<app>/report.md`: totals over all ledgers, one line per slice with a link to its report,
   everything left out, excluded or `needs_human`.

`next` says `done` only when every slice is proven on the final code, its ledger is complete, no source logic is without a
slice, and the report exists. A blocked slice does not stop slices that do not depend on it.

## Rules

- A slice answers for its own files only. When it needs shared code of an unfinished slice, the dependency is missing in
  `depends_on`: correct the backlog, do not write the class twice.
- The first slice scaffolds the target. Later slices build in it, keep its quality settings and extend the existing
  `GlobalExceptionHandler`, `application.yml` and entities instead of adding new ones.
- Changing `scope` of a finished slice means running it again from `discovery`.
