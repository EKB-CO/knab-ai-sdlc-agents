# Node API to Spring Boot (`node-spring`)

Backend slice: the whole API, or the part the request names, converted against the **existing PostgreSQL schema**.
The recorded HTTP contract measures parity for the requests it covers. Target: `<spring>/targets/spring/overview.md`.

| Stage | What is specific | Where |
|---|---|---|
| prerequisites | registry tokens, env vars with and without defaults, Postgres version from compose files | `<skill>/stages/02-prerequisites.md` |
| discovery | routes with full paths, validation schemas, middleware chains, SQL, schema introspection | [inventory](inventory.md) |
| oracle | scratch database, probe set, two recordings, volatile fields, contract file | [oracle](oracle.md) |
| decide | npm package to `be.*` capability to Spring option | [capabilities](capabilities.md) |
| plan | entities per table, then DTOs, repositories, services, middleware, controllers, global | [mapping rules](mapping-rules.md), `<skill>/stages/06-plan.md` |
| convert, verify | recorded examples in the context pack, contract replay with fix loop | `<skill>/stages/08-convert.md`, `<skill>/stages/09-verify.md` |
| review | API and security review is part of this kind | `<skill>/stages/11-review.md` |

## Slice and pairing rules

- Client and server often share one `package.json`. Capabilities come from what the **server code imports**.
- The schema is never re-derived from ORM models: the database is the truth and Java runs with `ddl-auto=validate`.
- A split `client/` and `server/` app: read the existing Node start script; when it points to a file under `server/`,
  discovery and planning use that scope; installs and test assessment still use the app root.
- If a frontend slice exists, its `handoff.json` lists the server files it left for this slice; plan compares units
  with it (`handoff_gaps`). Optional **verify UI**: build the original React app and serve it over the Spring jar,
  run the frontend slice's recorded browser suite on a scratch database, triage and repair as in `<skill>/stages/09-verify.md`.
  Without the suite or a buildable Spring jar, record `verify-ui: skipped` with the reason.
- An app that creates its own tables at start gets them as a Flyway baseline (`<spring>/targets/spring/code-style.md`, Persistence).
- File uploads and downloads (non-JSON bodies) are recorded as text; WebSockets and background jobs are not probed.
  State that limit in the report. Background jobs are converted all the same (`@Scheduled`) and proven by tests.
