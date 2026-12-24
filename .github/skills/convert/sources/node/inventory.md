# Node server inventory (discovery)

Read the server code of the slice (and the entry file that composes the app). Record in `inventory.json`:

- **Routes** with full paths: mount prefixes (`app.use('/api', router)`), `setGlobalPrefix`, Fastify `register`
  prefixes, Nest `@Controller('x')` plus method decorators. Per route: method, path, handler, path and query
  parameters, header reads, body shape.
- **Body shapes** from validation: zod, joi, yup, class-validator DTOs (including `PartialType`), entity bodies,
  `req.body.x` reads and aliases.
- **Status codes** a handler can send, including thrown Nest exceptions and `res.status(...)` calls; the **error
  body shape** each path produces.
- **Middleware chains**: global, mount-level, route-level; error and not-found handlers; auth guards and what they
  read (header names, env var with default).
- **SQL strings**: table, operation (select, insert, update, delete), insert columns, parameters; ORM access
  (Prisma, TypeORM, Sequelize, Knex).
- **Env vars** read with literal defaults; entry points; CommonJS and ES imports.
- **Facts for rule matching** per unit: `kinds` (entity, dto, repository, service, middleware, controller, global,
  module), `features` (`sql`, `validation`, `env`).

## Schema

Load the repo's own SQL into a scratch Postgres (`docker/compose.scratch.yaml`) and introspect: tables, columns, types,
nullability, defaults, identity, primary keys, unique, foreign keys, checks, enums. SQL is found in compose
`docker-entrypoint-initdb.d` mounts, Prisma migrations, or files named like `*schema*`, `migrations`, `*seed*`. A
Prisma app with a Postgres datasource and no SQL: run `prisma generate`, `prisma db push` (or `migrate deploy`) and the
seed against an **empty scratch database**, never the application's. Write `oracle/schema.md` (table per entity) and keep
the SQL files; they become `src/test/resources/schema/` in the target. If no schema can be found, record
`schema-missing` and set the stage `blocked`.

The list of routes, functions, messages, tables and jobs comes from `logic-ledger.mjs refresh`; describe the details here.

## Capabilities

Map each package the **server code imports** (client-only packages do not count) with the table in
[capabilities](capabilities.md#package-to-capability). Unknown runtime dependencies become `unknown:<package>`.
Ignored: `reflect-metadata`, `rxjs`, `tslib`, `body-parser`, `class-transformer`, `express`, Node built-ins, `@types/*`.
