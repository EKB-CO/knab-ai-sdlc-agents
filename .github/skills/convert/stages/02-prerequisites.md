# Prerequisites

Stage `prerequisites`. Read-only scan of the slice's source tree, no installs, no starts. Output
`.conversion/<slice>/prerequisites.md` and the source fingerprint. The point is to find out before the oracle stage
what would stop the original from running, prove which source was inspected, and choose a safe local fallback or a
blocker without asking the user.

## Preflight checks

- **Source path:** verify `run.json.source.repo_root` + `source.path` resolves to a readable, non-empty directory.
  Missing or empty source is `blocked` (`missing-input`).
- **Target path:** inspect `run.json.target.path` without deleting anything. Classify it as `empty`, `prior-run`,
  `unrelated` or `unknown`; unrelated non-empty targets are `blocked` because destructive cleanup or overwrite is not
  authorized. The target that earlier slices of the same queue wrote (`run.json` `app`) is a `prior-run`.
- **Toolchain:** record the runtime/build tools that later stages need (for example Node package manager, Java,
  Gradle, database CLIs). Missing tools warn here and block only the stages that require them.
  `dotnet-spring`: the original is never started, so do not look for a .NET SDK. Record whether a HAR file or a
  non-production service exists; without one the contract is derived from the code, which is `warned`, not `blocked`.
- **Source fingerprint:** run
  `node <skill>/scripts/source-integrity.mjs write .conversion/<slice> --source <source path>` on a fresh run.
  On resume, run `check` instead. If drift is found before discovery, mark discovery stale; after the oracle checkpoint,
  refresh discovery/oracle when safe or block when a safe refresh path is unavailable.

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
install or start), `unknown`. Only these stop the slice when no safe local fallback exists: registry credentials
referenced as variables, and secret-looking variables read without a default. Everything else becomes a warning with a
probe value, mock, skip marker, or reduced-confidence note. For `dotnet-spring` neither stops the slice: nothing of the
original is installed or started. Record a missing NuGet credential only when the source of a private package cannot be read.

## Mocks for the oracle stage

Local scratch services come from the kit's `docker/compose.scratch.yaml` when the
container is used: Postgres (scratch database, never the application's), Mongo (for a converted .NET service),
MinIO for S3, Mailpit for SMTP, Azurite for Azure storage, and a stub host that answers `200 {}` for other external hosts and logs every call
(it also takes canned answers). An OIDC issuer is not provided: use the team's own mock when the app signs in. List
which mock each item gets and the environment names the app reads (`AWS_ENDPOINT_URL`, `SMTP_HOST`,
`OIDC_ISSUER`). The app's own configured values win over mock defaults.

## Missing input behavior

Write the list of required variable **names** (never values) and where each is used. Check presence with a command
that prints nothing about the value (`test -n "${NAME:-}"`). Do not read, echo, log or store the values; never write
them to any file. When a value is missing, record one of:

- `mocked`: a local scratch/mock service can replace it.
- `skipped`: the oracle can skip the affected probe with a reason.
- `warned`: conversion can continue with reduced confidence.
- `blocked` (not for .NET originals, which are only read): the original cannot be installed, started or safely probed
  without a credential or value that cannot be mocked or skipped.

## Exit

Mark `prerequisites` `passed` when nothing required is missing, the target is safe to use, and source integrity is
baselined or clean. Mark it `warned` when continuing with mocked/skipped inputs or known reduced confidence (reason
`missing-input` or `source-drift-warning`), `blocked` when source/target state is unsafe or a required value has no
safe fallback. Continue to `discovery` when the stage is passed or warned.
