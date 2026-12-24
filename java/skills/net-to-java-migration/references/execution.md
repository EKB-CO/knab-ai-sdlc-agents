# Local and headless execution contract

## Consumer setup

Install `net-to-java-migration.agent.md`, this complete skill directory and the
complete `java-best-practices` skill using the shared library's ownership-safe
local installer. Do not copy library-maintenance instructions into a consumer.
The skill's references, config seed and Node validator travel together.
Node 20+ is needed only for offline prompt/output checks, not native discovery.

Place a reviewed copy of `templates/project.config.json` at the consumer root
as `migration.config.json`. Its source, target and workspace paths are relative
to that root, non-overlapping and free of links. The source must already exist.
Optional approved decisions, validated when present: `architecture` (`mode` `mirror`
or `custom`; `custom` needs nonempty `constraints`, `mirror` takes none),
`quality.format` (`tool`, optional `style`) and `quality.crap` (`tool`, `version`;
must be Gradle-compatible, never `crap4java`/Maven). Stage 09 completion requires
`quality.crap` to be configured; otherwise it is `blocked`. The headless adapter
digests the whole file, so these decisions are pinned with the rest of the config.
The validator never creates or edits files. A human must approve changes to
configuration, thresholds, optional stages and protected boundaries.

From the consumer, using the installed skill's `scripts/stage-contract.mjs`:

```powershell
node $validator prompt --project C:\work\consumer --config C:\work\consumer\migration.config.json --stage 00
node $validator validate --project C:\work\consumer --config C:\work\consumer\migration.config.json --stage 00 --result C:\work\consumer\migration\00-intake\result.json
```

Set `$validator` to the installed script's full path, e.g.
`$HOME\.copilot\skills\net-to-java-migration\scripts\stage-contract.mjs`.
On macOS/Linux use the same Node CLI with native absolute paths and
`~/.copilot/skills/net-to-java-migration/scripts/stage-contract.mjs`.
`prompt` emits a small JSON fragment with the observed dmtools
`params.cliPrompts` shape; it is NOT a complete runnable dmtools job.

## Stage output

Write each stage under `<workspace>/<id>-<name>/`. Stage 07 may be a single local task or the bounded headless implementation stage;
the latter executes the approved plan sequentially and reports all tasks.
Every stage writes `result.json` with this structure:

```json
{
  "version": 1,
  "stage": "00",
  "status": "awaiting-approval",
  "summary": "Intake decisions recorded; human review is required.",
  "artifacts": ["intake.md"]
}
```

Paths in `artifacts` are relative to that stage directory. Files must be real,
nonempty UTF-8 documents or reports, not symlinks or paths outside the workspace.
Non-gated successful stages use `completed`. Stage 07 also needs `taskId`
(the selected local task, or `approved-plan` for the headless stage).
Disabled stage 03 may use `skipped` with an empty artifact list.
For `blocked`, add a nonempty `blockers` string array, use an empty artifact list
if nothing was produced, and stop. Missing decisions/tools are not success.

Stage 09 completion additionally requires:

```json
{
  "quality": {
    "buildPassed": true,
    "formatPassed": true,
    "lineCoverage": 0.93,
    "maximumMethodCrap": 7.5,
    "evidence": {
      "build": "build.txt",
      "format": "format.txt",
      "coverage": "jacoco.xml",
      "crap": "method-crap.json"
    }
  }
}
```

Include those evidence files in `artifacts` alongside `quality-report.md`.
Coverage is a ratio, CRAP is the maximum across all measured in-scope methods.
CI must independently parse/recompute measurements from trusted tool reports;
the validator checks shape, bounds and file presence, not truth of model claims.
No compatible CRAP implementation is bundled. Select/pin one at intake or emit
`blocked`; do not substitute complexity-only metrics or claim Maven support.

## Executable headless adapter

Use [the owned adapter and policy template](headless.md), not the bare `prompt`
fragment, for factory execution. It selects the native migration agent, checks
prerequisites and revision-bound receipts, validates output, detects persistent
protected-content changes, owns its exclusive lock and archives explicit retries.
Its generated standalone Teammate runner has no inherited pre/post/timer actions
and disables response attachments and comments.

CI supplies the recorded payload/runtime, read-only mounts, independent checks
and human approval receipts. The adapter mechanically validates their identities
and digests; it does not perform a human approval or certify semantic equivalence.
Source mounts and worker identity restrictions are still necessary: digest checks
detect lasting changes, not attempted writes that were later undone.

The worker can read/write through native tools but is denied shell execution and
built-in MCPs. Trusted CI performs formatting/tests/measurement in an isolated copy
of the bound target and then supplies independent check receipts. A worker without
the needed tool reports must produce `blocked`, never invent successful runs.

No runtime installation, live dispatch, publication or tracker transition is
included. Dart dmtools remains the default; Java dmtools requires explicit
selection. Live provider discovery, native invocation evidence and Teammate
runtime compatibility must still be checked on the approved worker.
