# Owned headless adapter

`scripts/headless-adapter.mjs` is an executable, nonpublishing stage adapter for
approved CI workers. It works directly from Jenkins/Actions or through its
generated standalone dmtools Teammate config. It never runs dmtools itself.
Do not invoke real workers from a teammate's local machine.

## Prepare trusted CI configuration

Use [the policy seed](../templates/headless.policy.json). Replace every placeholder,
store it outside the consumer project and protect it from the worker identity.
Source, consumer, library payload and control paths must be absolute; project,
payload and control roots must be separate. The pinned library checkout is
read-only. Fetch the latest requested project/shared refs at startup and record
their resolved revisions; hold those snapshots fixed for that run. The full
payload revision and bundle fingerprint identify that resolved snapshot, not a
new release-approval requirement or a prerequisite for local installation.

This read-only command can also be used locally to prepare a reviewed policy:

```powershell
node $adapter fingerprint --payload C:\ci\pinned-knab-ai-sdlc-agents
```

`$adapter` is the absolute path to this skill's `scripts\headless-adapter.mjs`
in the pinned library. The fingerprint includes the complete migration and Java
skills plus the migration agent, including scripts/references. It excludes the
local-only factory agent. A change to any included file invalidates the pin.

Supply the pinned Copilot native executable. On Windows, where npm often exposes
a `.cmd` or `.ps1` launcher, instead set `copilotExecutable` to the absolute Node
binary and `copilotPrefixArgs` to a single absolute pinned Copilot JS entrypoint.
Shell launchers, permission flags in prefixes, floating `npx` installation and
model/provider fallbacks are not supported. CI manages authentication; the adapter
passes only standard process paths and Copilot/GitHub authentication variables
to the subprocess, not tracker credentials or the full CI environment.

The control root contains `state.json`, an exclusive `migration.lock`,
`native/` (only the migration agent and two skills), isolated `runtime-home/`,
trusted `checks/`, trusted `approvals/` and archived `attempts/`. CI must make
policy, native assets, receipts and state inaccessible for worker writes while
allowing the adapter's trusted process to update state. `runtime-home/` is the
CLI's own runtime state, never source-managed or published. The adapter passes
only `native/` via the verified CLI `--add-dir` mechanism; it does not grant access
to the rest of the control root.

## Run a bounded stage on approved CI

Generate the Teammate config **on the execution host** so its absolute command
paths match that host:

```powershell
node $adapter runner --policy C:\ci\trusted\migration-policy.json --stage 00
```

Save stdout as the consumer's reviewed runner JSON. The generated job uses the
observed `name: Teammate`, `params.cliCommands`, `params.cliPrompts`,
`skipAIProcessing`, `outputType`, `inputJql`, `alwaysPostComments` and
`attachResponseAsFile` keys. `inputJql` is a CI-approved single-ticket selection,
not an imposed tracker lifecycle. There is no `parent`, pre/post action or timer;
do not merge it into an inherited publishing development job. A dmtools-appended
prompt-file argument is accepted but deliberately ignored; ticket text cannot
select a stage, change policy or request publication.

Alternatively Jenkins/Actions can invoke the owned adapter directly:

```powershell
node $adapter worker --policy C:\ci\trusted\migration-policy.json --stage 00
```

This is **headless-only**. It uses explicit native `--agent net-to-java-migration`,
trusted `--add-dir`, isolated `COPILOT_HOME`, no auto-update, no questions, no
built-in MCPs and no shell permission. Native read/write tools are allowed; no
blanket `--allow-all`, session resume or automatic model retries are used.
This avoids the inspected reference wrapper's broad permissions and its
development job's auto-commit/PR/tracker actions.

The adapter invokes at most one model process per call, uses the policy timeout
(1..3600 seconds), bounds attempts to at most three, validates `result.json`,
and emits JSON with `stage`, `status`, `invoked` and a revision `binding`.
Successful worker work becomes `awaiting-verification`; this is not stage
acceptance. Native artifact existence is not proof of actual skill invocation.
Bounded provider JSONL/stdout and stderr are saved privately under
`runtime-home/<stage>-<attempt>.jsonl` and `.stderr.txt` for the independent
verification job. They may contain sensitive project information: restrict
access/retention and never commit or publish them. The adapter does not print
provider responses or stderr into its result.

## Independent checks and human approval

A trusted CI verification job evaluates the **bound target in an isolated copy**
(including formatter/Gradle tests and independently measured quality reports)
and inspects provider evidence for skill invocation/reference reads. Do not run
checks in the bound source/target roots and thereby invalidate their digests.
It writes `<controlRoot>/checks/<stage>.json`:

```json
{
  "version": 1,
  "stage": "00",
  "project": "ABSOLUTE_CONSUMER_PATH",
  "policyDigest": "SHA256_FROM_BINDING",
  "configDigest": "SHA256_FROM_BINDING",
  "sourceDigest": "SHA256_FROM_BINDING",
  "payloadDigest": "SHA256_FROM_BINDING",
  "payloadRevision": "FULL_REVISION_FROM_BINDING",
  "resultDigest": "SHA256_FROM_BINDING",
  "artifactDigest": "SHA256_FROM_BINDING",
  "targetDigest": "SHA256_FROM_BINDING",
  "approved": true,
  "nativeSkillInvoked": true,
  "referenceRead": true,
  "stageExitVerified": true
}
```

Copy the adapter's binding exactly; assertions must come from independent
verification, not model output. Stage 09 also requires `qualityVerified: true`,
and stage 10 `parityVerified: true`. In stage 07, verify every approved-plan task,
dependency and acceptance criterion, not just the last reported task. Missing
reports/tooling or false assertions block acceptance.

Stages 00/04/06 additionally need `<controlRoot>/approvals/<stage>.json`, containing
the same binding, `approved: true` and an `approver` from the policy's human
allowlist. Only the protected human approval job writes it after explicit approval.
The adapter never grants an approval, infers one from confidence or rewrites
the worker's `awaiting-approval` result to `completed`.

Invoke `worker` again for the same stage to reconcile receipts **without another
model call**, or request the next sequential stage. Every earlier stage must be
accepted (`completed`, `approved` or the deterministic disabled-stage-03 skip).
Missing, rejected, stale or removed receipts, changed prior artifacts, changed
policy/config/source/payload or out-of-band target edits stop execution before
another worker. State keeps the original worker result and its exact digests.

## Source safeguards, failure and recovery

The adapter compares source and protected project content before/after invocation,
checks prior stage artifacts and refuses Java target changes outside stages 07/08.
It detects changes to policy, native assets, state, lock and receipt trees during
the worker. This is **not OS sandboxing**: CI must also mount source read-only,
restrict writable paths to the approved target/current artifacts and keep
approval credentials out of the worker. Write-and-restore attempts and external
network side effects cannot be prevented by content hashes.

Zero exit means a well-formed adapter result, not completion: examine `status`.
`blocked`, `awaiting-verification` and `awaiting-approval` stop progression.
Failures/timeouts exit nonzero and retain diagnostic artifacts and attempt count.
Controlled exits release the exclusive lock. A crash may leave it; an operator
must verify the recorded PID/run is no longer active before removing that exact
lock file. There is no automatic stale-lock takeover.

For a **recorded blocked** result, an authorized CI operator may explicitly run:

```powershell
node $adapter retry --policy C:\ci\trusted\migration-policy.json --stage 07
```

This archives the exact previous result, declared artifacts and binding under
`attempts/<stage>-<attempt>/artifacts/` with a separate `binding.json`, removes
only the recorded `result.json`, preserves
Java/artifact work, and starts one bounded attempt. It never automatically retries
or overwrites accepted output. An interrupted/unrecorded result requires operator
review/quarantine; the adapter refuses to adopt it. A changed run identity needs
a new reviewed control root, not a silent ledger reset.

## Evidence and remaining environment checks

Offline tests run the actual generated CLI command plus a mock Copilot executable,
exercise all stages, receipt progression, replay/idempotence, explicit retry,
timeouts, lock contention and lasting protected-content edits. They make no
model, tracker, dmtools or network calls.

Live CI still must verify its pinned Dart dmtools/Teammate command parser,
permission grammar and native Copilot discovery/invocation evidence. Java dmtools
is only an explicitly selected alternative. Real identities, credentials, mounts,
quality tooling and semantic verification are consumer-specific inputs, not
missing adapter implementations or evidence established by mocks.

CLI selection/permission/JSONL options were checked against local `copilot --help`
and the [official programmatic reference](https://docs.github.com/en/copilot/reference/copilot-cli-reference/cli-programmatic-reference).
No local model or dmtools invocation was used for that check.
