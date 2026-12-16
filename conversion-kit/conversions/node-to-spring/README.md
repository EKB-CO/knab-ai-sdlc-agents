# Node API to Spring Boot

Converts a chunk of a Node.js API (Express, Fastify, NestJS, routing-controllers) to Spring Boot 3 on Java 21 with the
Gradle wrapper, against the existing PostgreSQL schema. Kind `node-spring`, skill `conv-node-to-spring`, target
`conv-target-spring-gradle`.

## Prerequisites

- Node and the app's package manager (to run the original), Java 21 (for the target), Docker for scratch services.
- A scratch PostgreSQL: `conversion-kit/docker/compose.scratch.yaml`. The application's own database is never used.
- The schema as SQL (compose init mounts, Prisma migrations, `*schema*`, `*seed*` files) or a Prisma schema.
- Registry tokens as environment variables if lockfiles point to a private registry.

## Example

```text
Use conv-lead to start a conversion slice: the products and orders routes of apps/acme-api (Express) to Spring Boot.
Run one stage at a time and stop at every gate. Do not commit or push.
```

At the oracle gate read `.conversion/<slice>/gates/oracle.md`: the probe list per resource, the recorded pairs, the
volatile fields (compared by type only) and the expected side effects. Approve when the contract describes the
behaviour you must keep.

## What you get

`services/acme-api-java/` on branch `conv/<slice>`: entities per table, DTOs, repositories, services, interceptors,
controllers and global handlers, with unit tests and integration tests on PostgreSQL, the contract replayed against the jar,
an API and security review (`review/api-review.md`), and a report.

## Limits

Parity is measured only for the recorded requests. Uploads and downloads are recorded as text; WebSockets and
background jobs are not probed. Koa and other frameworks are not in the supported list. The schema is never changed by
the application (`ddl-auto=validate`).
