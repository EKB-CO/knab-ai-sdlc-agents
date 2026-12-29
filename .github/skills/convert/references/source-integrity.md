# Source integrity

Source integrity gives a conversion slice a portable baseline for "which source did we inspect?" It is detection, not
a sandbox. The original source still needs environment-level protection where available: read-only mounts in headless
containers, repository permissions, or client-specific tool hooks.

## Artifact

`scripts/source-integrity.mjs write .conversion/<slice> --source <source path>` writes
`.conversion/<slice>/source-fingerprint.json`:

- `summary.files`, `summary.bytes`, `summary.root_sha256`
- per-file relative path, size and SHA-256
- ignored generated directories

It never stores source contents, environment values or credentials.

Generated/cache directories are ignored by default: `.git`, `.conversion`, `node_modules`, `dist`, `build`,
`coverage`, `.next`, `.nuxt`, `.angular`, `.gradle`, `.turbo`, `.venv`, `out`, `target`.

`build`, `coverage`, `out` and `target` can also be business names. Below a `src` folder they are part of the baseline,
unless a project file (`package.json`, `pom.xml`, `*.csproj`, ...) is next to them: then a tool writes there.

## Lifecycle use

- **Prerequisites:** write the baseline on a fresh run; check it on resume.
- **Discovery/oracle:** if the source drifts, refresh discovery and re-capture the oracle before converting.
- **Review/report:** check the baseline again and include the result in review evidence and `metrics.json`.
- **Final gate:** do not claim equivalence against an unchecked or drifted source. Say `source_integrity: drift` and
  list the changed/added/removed paths, or return to discovery/oracle.

## Runtime hardening

Native Copilot skills cannot assume a Claude `PreToolUse` hook or another client's permission model. Consumer projects
may add those controls, but this library keeps the portable contract in files and deterministic checks. In headless
runs, prefer mounting the original source read-only and writing all target code to the target path named in `run.json`.
