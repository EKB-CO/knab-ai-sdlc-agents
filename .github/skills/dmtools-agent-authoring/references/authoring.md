# Runner and action authoring reference

Adapted from the user-provided skill inspected on 2026-12-11. File names/keys
below are lookup pointers in pinned upstream sources, not guaranteed APIs.

## Inspect before editing

- In `dmtools-agents`: nearest root runner JSON, project config loader, validators,
  README, generated `docs/agents` and `snapshots`. Generated files must be
  regenerated with the pinned generator, not manually edited.
- In dmtools-dart: command builder, instruction processor, CLI run processor,
  job runner, QuickJS bridge and pack resolution.
- For Java: verify its selected version separately; do not assume QuickJS and
  GraalJS expose the same host behavior.

The reference uses root `parent.path`, `params.cliCommands`, `cliPrompts`,
`additionalInstructions`, tracker-specific prompts and pre/post/timer JS actions.
Inspect append/replace/section merge semantics, path resolution, condition scripts
and wrapper additions. Do not use floating parent `@latest` for released factory runs.
`pack:` content resolves within a pack, not this arbitrary shared repository.

## JS and contracts

Reuse supported CommonJS/host APIs; no assumed Node/browser APIs in embedded JS.
The reference pack uses hoisted `require`, plain functions and conservative
syntax. Verify the pinned pack tests before modernizing code or applying Java
GraalJS restrictions globally to Dart QuickJS.

Actions must validate model outputs before publishing, be idempotent and release
locks on all controlled exit paths. Missing material input returns structured
blocked/needs-input with artifact versions and a resume key. Validate approved
paths, verdict enums and required fields; model output cannot choose arbitrary
shell commands or publish targets.

Keep baseline/security constraints enforced without eagerly embedding procedures.
Input artifacts and contract references are small bridge entries; supporting
material loads natively on demand. Never assume ordinary URLs or unreadable paths
are expanded correctly by `InstructionProcessor`.

## Tests

Follow the target's registered test suites with mocked host tools and exact output
contracts. Reference JSON suites and Node fallbacks require checking availability.
Fake CLI execution can test wiring without model calls, but post-actions may
still mutate trackers/SCM: run it only in isolated authorized headless CI with
test targets and verified nonpublishing settings. No universal dry-run flag.
