---
name: conv-prerequisites
description: Scan a source slice for what is needed to install, build and start the original (registries and credentials, runtime versions, services, env vars, external hosts, CLIs), classify each item, plan mocks, and ask only for values without which the original cannot run. Use for the prerequisites stage of any conversion slice.
---

# Prerequisites

Stage `prerequisites`. Read-only scan of the slice's source tree, no installs, no starts. Output
`.conversion/<slice>/prerequisites.md` and the source fingerprint. The point is to find out before the oracle stage
what would stop the original from running, prove which source was inspected, and ask for missing input once.

## Preflight checks

- **Source path:** verify `run.json.source.repo_root` + `source.path` resolves to a readable, non-empty directory.
  Missing or empty source is `blocked` (`missing-input`).
- **Target path:** inspect `run.json.target.path` without deleting anything. Classify it as `empty`, `prior-run`,
  `unrelated` or `unknown`; unrelated non-empty targets stop for a human decision.
- **Toolchain:** record the runtime/build tools that later stages need (for example Node package manager, .NET SDK,
  Java, Gradle, database CLIs). Missing tools warn here and block only the stages that require them.
- **Source fingerprint:** run
  `node <conv-workflow>/scripts/source-integrity.mjs write .conversion/<slice> --source <source path>` on a fresh run.
  On resume, run `check` instead. If drift is found before discovery, mark discovery stale; after oracle approval,
  block until a person chooses whether to refresh discovery/oracle or continue with reduced confidence.

## Scan

- **Registries and credentials:** `.npmrc`, `.yarnrc.yml`, `gradle.properties`, Maven `settings.xml` (for Java
  libraries the source uses), NuGet sources, private registry hosts, token variables like `${NPM_TOKEN}`.
- **Runtimes:** `.nvmrc`, `engines`, `packageManager`, lockfile kind (pnpm, yarn, npm, bun), `global.json`,
  `TargetFramework`, Java version, Postgres version from compose files.
- **Services:** compose files, database init scripts (`docker-entrypoint-initdb.d`), Mongo, Redis, queues.
- **Env vars:** `.env.example`, every `process.env.X`, `import.meta.env.X`, `Configuration["X"]`, `${X}` in config,
  with and without a default value. Secret-looking names (token, key, secret, password) read without a default are
  required.
- **External hosts and CLIs:** hostnames in code or config, SDKs (AWS, Azure), CLIs called from scripts.

## Classify every item

`present` (in the repo), `deducible` (safe default can be derived), `mockable`, `required` (no default, needed to
install or start), `unknown`. Only these stop the slice: registry credentials referenced as variables, and
secret-looking variables read without a default. Everything else becomes a warning with a probe value.

## Mocks for the oracle stage

Local scratch services come from the kit's `docker/compose.scratch.yaml` when the
container is used: Postgres (scratch database, never the application's), Mongo (.NET), MinIO for S3, Mailpit for
SMTP, Azurite for Azure storage, and a stub host that answers `200 {}` for other external hosts and logs every call
(it also takes canned answers). An OIDC issuer is not provided: use the team's own mock when the app signs in. List
which mock each item gets and the environment names the app reads (`AWS_ENDPOINT_URL`, `SMTP_HOST`,
`OIDC_ISSUER`). The app's own configured values win over mock defaults.

## Ask for what is missing

Write the list of required variable **names** (never values) and where each is used. Ask the user to export them in
the shell or container environment. Check presence with a command that prints nothing about the value
(`test -n "${NAME:-}"`). Do not read, echo, log or store the values; never write them to any file. The user may
approve continuing without them: record that, and expect the oracle stage to skip what needs them.

## Exit

Mark `prerequisites` `passed` when nothing required is missing, the target is safe to use, and source integrity is
baselined or clean. Mark it `warned` when the user continued without values or with known reduced confidence (reason
`missing-input` or `source-drift-approved`), `blocked` when they did not answer or the source/target state is unsafe.
Stop; next stage `discovery`.
