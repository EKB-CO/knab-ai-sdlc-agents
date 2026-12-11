# Dart runtime setup reference

Based on dmtools-dart source/docs inspected on 2026-12-11. Recheck the pinned
version before generating runnable CI configuration.

## Bootstrap on headless workers

- Select an approved immutable `epam/dmtools-dart` release/commit and verify asset
  checksums independently. Never execute floating `latest`/`main` installers.
- The documented prebuilt AOT bundle includes the binary, QuickJS native library
  and launcher setting `JSR_QUICKJS_LIB`; prebuilt use needs no Dart SDK.
- Keep executable/library layout intact and record the resolved executable path.
  Dart and Java installations can both expose `dmtools`; do not rely on PATH order.
- The inspected installer checks checksums best-effort and can install global
  skills sourced from Java dm.ai. Verify pinned options such as `--no-skills`;
  preserve curated skills and use approved project-scoped native materialization.
- For a selected source build, the pinned docs require `dart pub get` and
  `make native` before Dart execution/tests. Confirm worker toolchain requirements.

## Configuration

The inspected `lib/src/config/property_reader.dart` resolves per-job/static
overrides, `config.properties`, project-root/working-directory `dmtools.env`,
OS environment, then method default. Root discovery uses Gradle settings markers,
not `pubspec.yaml`; tier-specific empty-value behavior matters. Verify the actual
cwd and higher-precedence files before assuming CI environment settings win.

Confirm integration keys in pinned `lib/src/config` and
`test/integration/README.md`. Scope `DMTOOLS_INTEGRATIONS` to verified needs.
Use CI secret management, never values in shared files/prompts/logs. Keep
`dmtools.env` and `dmtools-local.env` out of source control.

## Worker-side checks, not local commands

After separately authorized headless bootstrap:

```text
dmtools --version
dmtools --help
dmtools doctor
dmtools list
```

`doctor` checks presence, not connectivity. `list` checks catalog availability,
not successful calls. Connectivity probes need verified schemas and separately
approved read-only targets. A `dmtools run` configuration can mutate tracker/SCM
state; no universal safe dry-run flag is assumed.

For Copilot, verify `.github/skills/<name>/SKILL.md` and supporting assets in the
actual headless working directory. Required native invocation and least-privilege
reviewer behavior need real dmtools/provider evidence. Missing skills, files,
permissions or observable required invocation must block, not fall back to
prompt injection. Token/cache semantics are provider-specific; unavailable
telemetry is unavailable, not zero.
