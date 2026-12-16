---
name: conv-node-to-spring
description: Kind knowledge for converting a slice of a Node.js API (Express, Fastify, NestJS, routing-controllers) to Spring Boot 3 on Java 21 against the existing PostgreSQL schema - inventory, recorded HTTP contract oracle, mapping rules, capability catalog and stage deltas. Load with conv-workflow for any node-spring slice.
---

# Node API to Spring Boot (`node-spring`)

Backend slice: one resource group or controller group of the API, converted against the **existing PostgreSQL schema**.
The recorded HTTP contract measures parity for the requests it covers. Target: `conv-target-spring-gradle`.

| Stage | What is specific | Where |
|---|---|---|
| prerequisites | registry tokens, env vars with and without defaults, Postgres version from compose files | `conv-prerequisites` |
| discovery | routes with full paths, validation schemas, middleware chains, SQL, schema introspection | [inventory](references/inventory.md) |
| oracle | scratch database, probe set, two recordings, volatile fields, contract file | [oracle](references/oracle.md) |
| decide | npm package to `be.*` capability to Spring option | [capabilities](references/capabilities.md) |
| plan | entities per table, then DTOs, repositories, services, middleware, controllers, global | [mapping rules](references/mapping-rules.md), `conv-planning` |
| convert, verify | recorded examples in the context pack, contract replay with fix loop | `conv-convert-loop`, `conv-verify-triage` |
| review | API and security review is part of this kind | `conv-review-report` |

## Slice and pairing rules

- Client and server often share one `package.json`. Capabilities come from what the **server code imports**.
- The schema is never re-derived from ORM models: the database is the truth and Java runs with `ddl-auto=validate`.
- A split `client/` and `server/` app: read the existing Node start script; when it points to a file under `server/`,
  discovery and planning use that scope; installs and test assessment still use the app root.
- If a frontend slice exists, its `handoff.json` lists the server files it left for this slice; plan compares units
  with it (`handoff_gaps`). Optional **verify UI**: build the original React app and serve it over the Spring jar,
  run the frontend slice's approved browser suite on a scratch database, triage and repair as in `conv-verify-triage`.
  Without the suite or a buildable Spring jar, record `verify-ui: skipped` with the reason.
- File uploads and downloads (non-JSON bodies) are recorded as text; WebSockets and background jobs are not probed.
  State that limit in the report.
