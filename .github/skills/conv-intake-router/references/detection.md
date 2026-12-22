# Detection rules

Use manifests and entry points; do not read every file. Record the evidence (file and key) in `intake.md`.

## React frontend (`react-angular`)

- `package.json` has `react` and `react-dom`, plus a bundler or framework: `vite`, `react-scripts`, `webpack`,
  `parcel`. Entry: `src/main.tsx|jsx`, `src/index.tsx|jsx`, a `ReactDOM.createRoot` call.
- Special cases to flag, not to refuse: Next.js and Remix (server rendering, file-system routing) lower confidence;
  server files in the same tree are backend, see below.
- Monorepo: `pnpm-workspace.yaml`, `workspaces` in the root `package.json`, `nx.json`, `turbo.json`, `lerna.json`.
  The target app is the folder the user names. Internal workspace packages the app imports (`workspace:*`) come
  into scope; internal packages that depend on a server package (`express`, `pg`) are backend, not frontend.

## Node backend (`node-spring`)

- Dependency on `express`, `fastify`, `@nestjs/core`, `routing-controllers`, `koa` (Koa: flag, not in the factory's
  supported list). Entry: a file calling `listen`, `NestFactory.create`, or a `start` script pointing at `server/`.
- Database: `pg`, `prisma`, `typeorm`, `sequelize`, SQL files, `docker-entrypoint-initdb.d` mounts. The supported
  target database is PostgreSQL. A different database is recorded as unsupported for this slice unless a safe
  PostgreSQL-compatible path is evident.

## One package with both sides

`package.json` with `react` and `express`, folders `client/` and `server/`, one manifest. Emit two slices:
`frontend` with app path `client`, `backend` with app path `server`, repo root the repository root. If a client
file imports a server-only package, or a server file renders React, choose the smallest evidenced backend slice first
and record the ambiguous files in `handoff.json`. Server-looking files in a frontend tree are: files that import or
`require` a server package, files used only by server files,
files starting with `'use server'`, route handlers (`app/**/route.ts`, `pages/api/**`).

## ASP.NET Core (`dotnet-spring`)

- `*.csproj` with `Microsoft.NET.Sdk.Web` or a reference to `Microsoft.AspNetCore.*`; `Program.cs` with
  `WebApplication.CreateBuilder`; controllers deriving from `ControllerBase`, or Minimal API `MapGet` calls.
- Data: MongoDB (`MongoDB.Driver`), EF Core, Dapper. Outbound HTTP clients are listed; calls to Appian web
  APIs (`/suite/webapi/`) are tagged for repointing.
- Class libraries and worker services without HTTP endpoints are out of the factory's scope: record as unsupported and
  stop that slice.

## Appian (`appian-spring`, `appian-angular`)

- An export: a folder or ZIP of XML with a manifest (`META-INF/manifest.xml`), `application/*.xml` and
  `content/*.xml` (rules, constants, data, integrations, interfaces, process models, web APIs, security). Real
  exports vary in layout; read what is there. SAIL expressions in `.sail` or XML are source text.
- Appian MCP access or non-production URLs are evidence sources, not exports. Credentials stay in the user's
  MCP configuration and environment, never in files.
- Logic objects (rules, constants, data types and stores, integrations, process models, web APIs, groups) belong to
  `appian-spring`. Interfaces, sites, record views and task forms belong to `appian-angular`, which depends on the
  OpenAPI of the completed local `appian-spring` slice.

## Confidence

State confidence per slice: `high` (manifest and entry point agree), `medium` (one signal missing),
`low` (guesswork). For `medium`, choose the best-evidenced kind and record the missing signal. For `low`, block the
slice as unsupported/ambiguous instead of asking for confirmation.
