# Node API to Spring Boot

Converts a chunk of a Node.js API (Express, Fastify, NestJS, routing-controllers) to Spring Boot 4 on Java 21 with the
Gradle wrapper, against the existing PostgreSQL schema. Kind `node-spring`, source `sources/node/` and target
`targets/spring/`, both in the `java-spring-conversion` skill.

## Prerequisites

- Node and the app's package manager (to run the original), Java 21 (for the target), Docker for scratch services.
- A scratch PostgreSQL: `conversion-kit/docker/compose.scratch.yaml`. The application's own database is never used.
- The schema as SQL (compose init mounts, Prisma migrations, `*schema*`, `*seed*` files) or a Prisma schema.
- Registry tokens as environment variables if lockfiles point to a private registry.

## Example

```text
Use conv-lead to convert the whole application apps/acme-api (Express) to Spring Boot.
Run continuously until done or blocked. Do not commit or push.
```

Name routes instead to convert only those (`the products and orders routes of apps/acme-api`).

To check the oracle, read `.conversion/<slice>/gates/oracle.md`: the probe list per resource, the recorded pairs, the
volatile fields (compared by type only) and the expected side effects. If the contract does not
describe the behaviour you must keep, set `status: changes-requested` with a comment.

## What you get

`services/acme-api-java/` on branch `conv/<slice>`: entities per table, DTOs, repositories, services, interceptors,
controllers and global handlers, with unit tests and integration tests on PostgreSQL, the contract replayed against the jar,
an API and security review (`review/api-review.md`), and a report.

## Limits

HTTP details that the framework decides (compression, charsets, header limits, path case) follow Spring and are listed in
the report. Parity is measured only for the recorded requests. Uploads and downloads are recorded as text; WebSockets are not
probed; background jobs are converted and proven by tests. Koa and other frameworks are not in the supported list. The schema is never changed by
the application (`ddl-auto=validate`).
