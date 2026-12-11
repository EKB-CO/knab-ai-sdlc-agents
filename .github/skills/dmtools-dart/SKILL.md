---
name: dmtools-dart
description: Design, configure and troubleshoot headless factory setup for the pure-Dart dmtools-dart runtime with QuickJS, native Copilot, GitHub Actions/Jenkins and Jira/Confluence integrations. Use for Dart runtime bootstrap, configuration, dependency or provider-loading tasks. Execution is on approved CI workers, never a teammate's local machine.
---

# dmtools-dart factory setup

Default runtime for this library: [epam/dmtools-dart](https://github.com/epam/dmtools-dart).
This skill adapts the user-provided `dmtools-cli-setup` knowledge to a portable
native Copilot bundle. It is not a local CLI installation procedure.

## Procedure

1. Identify approved runtime/payload/pack/CLI versions, CI worker platform, task
   inputs, GitHub Actions/Jenkins stage ownership, Jira lifecycle and Confluence
   artifact locations. Keep credentials out of the configuration artifact.
2. Check the pinned repository's README, GOAL, instructions, installer and relevant
   Dart implementation. Do not infer Dart capability from Java DM.AI parity.
3. For bootstrap/configuration work, read
   [runtime setup](references/runtime-setup.md) on demand.
   Prebuilt AOT binaries need their QuickJS library, not a JVM or Dart SDK.
4. Draft only requested configuration/scripts and a headless validation plan.
   Local Copilot uses the native agent/skill bundle directly, without dmtools.
   Do not install/run dmtools or trigger CI as part of this procedure.
5. Verify native payload placement in the planned actual Copilot cwd. No eager
   skill bodies in `cliPrompts`; no all-skills startup read. Required headless
   invocation/permissions must be verified through the real provider route.
6. Handoff runtime identity, requested changes, unresolved decisions, sanitized
   evidence and worker-side validation steps. Missing dependencies or unsupported
   required invocation must block explicitly.

GitHub Actions and Jenkins are integration targets, not interchangeable job APIs.
Map one owner per stage and verify dispatch/status reconciliation. Use only
minimum Jira/Confluence/GitHub credentials on workers; local model/tool access
must not acquire factory service secrets.

## Expected output

A scoped setup/change artifact plus a validation checklist: selected runtime
and CI owners, pinned inputs, configuration sources, native dependencies,
integration prerequisites, output contracts, authorization gates and evidence
still required. Do not report planned checks as executed.
