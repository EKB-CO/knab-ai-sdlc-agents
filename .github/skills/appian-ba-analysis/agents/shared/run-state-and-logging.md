# Run state, resume and logging (contract for all BA agents)

Applies to the Inventory, Story Writer and Verification coordinators and their subagents. Purpose: after a network failure, a crash or a lost session, an agent continues from the last completed unit of work and repeats nothing that is already done and valid.

The contract is the same for every agent. Each agent file names its own **units** (section "Units" below) and its own folder; everything else is here.

## 1. Three files, three roles

| File | Role | Written how | Used for |
|---|---|---|---|
| `state.json` | The only source for resume. Small, machine-readable ledger of the plan and of every unit. | Rewritten atomically: write `state.json.tmp`, flush, rename over `state.json`. | Resume, reconcile, progress. |
| `run-log.jsonl` | Append-only events. | One JSON line per event, appended. Never rewritten. | Audit and diagnosis. Never used for resume. |
| `progress.md` | Human-readable summary. | **Generated** from `state.json`. Never edited by hand and never trusted by the agent. | People. |

Each agent keeps these in its own folder (`apps/<APP>/work/` for the inventory, `apps/<APP>/stories/`, `apps/<APP>/verification/`, and `registry/` for the project-level steps), written by `tools/ba_state.py` (section 6). There is **one logging system**: every step, timing (`durationMs` in `--counts`), batch summary and decision is written by `tools/ba_state.py` into `run-log.jsonl` and `state.json`. The inventory's `run.json` is the human run report (input hashes, guides read, checklist outcomes, sample results, `selfCheck`), written by the agent; it is not a log.

## 2. State is a ledger of units

```json
{
  "runId": "RUN-<YYYYMMDD>-<HHMMSS>-<agent>", "agent": "...", "app": "<APP>", "mode": "full|change",
  "plan": { "units": ["u1", "u2"], "writtenAt": "..." },
  "inputs": { "<name>": { "path": "...", "hash": "..." } },
  "units": {
    "u1": { "kind": "...", "status": "pending|in_progress|done|failed|blocked|skipped|stale",
            "inputHash": "...", "outputPath": "...", "outputHash": "...",
            "attempt": 1, "startedAt": "...", "endedAt": "...", "error": "" }
  },
  "decisions": [ { "ts": "...", "what": "...", "why": "..." } ],
  "limitations": [ "..." ]
}
```

Unit ids are deterministic and have the form `<kind>:<ref>` (for example `batch:b3`, `pass:3b`, `import:<APP>`, `story-group:A-05`), derived from the kind and the object, batch or story ids, so a re-plan after a crash yields the same ids.

## 3. Rules

1. **Plan first.** Write the plan (batch plan, story plan, check plan) into `state.json` before executing it. Resume continues the stored plan; it does not re-plan. A re-plan is allowed only when an input changed (rule 6).
2. **Checkpoint per unit**, not per tool call. Set `in_progress` before starting; set `done` only after the output is written **and** validated.
3. **Atomic outputs.** Write to a temporary name, validate, rename. A half-written file never carries its final name. Applies to pass files, story files, reports and `state.json`.
4. **Idempotent units.** Re-running a unit overwrites its own output; it never appends. Story blocks are upserted by story id; findings by finding id.
5. **Reconcile on resume.** Never trust the ledger alone. For every `done` unit check that `outputPath` exists and its hash equals `outputHash`; if not, mark it `pending`. Treat every `in_progress` unit as not done. Delete leftover `*.tmp` files.
6. **Input fingerprint.** Record the hash of every input the run used (export files, MCP version ids, upstream registers, the findings file). At resume, recompute. A changed input marks the units that used it `stale`; only those units are redone. This is the same dirty-set idea as change mode (`agents/shared/change-mode.md`), so one mechanism serves both.
7. **Retries with error classes.** Classify a failure: `network`, `denied` (HTTP 403), `rate-limit` (429), `validation` (checker or schema), `context` (too large), `other`. Retry `network` and `rate-limit` with backoff, at most 3 times. Retry `validation` once, giving the checker's message back to the unit. `denied` is never retried: it becomes a Known Issue (source "access denied"). `context` splits the unit. After the limit the unit is `blocked`; continue with independent units and report every blocked unit at the end. Never skip silently.
8. **Subagent contract.** A subagent writes exactly one output file for its unit and returns a short summary only. The coordinator checks that the file exists and is valid; if not, it respawns the unit with the same input. A lost subagent context loses nothing, because the output is on disk.
9. **Single writer.** On start, create `<work>/run.lock` containing the run id, the host and a timestamp. If a lock exists and its timestamp is less than 30 minutes old, stop and tell the user another session may be running. A stale lock may be taken over; log the takeover. The lock file content is `{runId, host, pid, ts}`. Remove the lock at a clean end. **Project-level documents** (the Registry of Known Issues with its Risk Register, and the Portfolio Index) have one shared project lock, `registry/run.lock`, with the same rules; the registry import and the Portfolio Index build run under it, so two applications never allocate the same `KI-` or `RK-` code. **Scripts inside a run inherit the lock:** `ba_state.py init` prints the run's `runId`; the scripts that take the project lock themselves (`ki_import.py`, `ki_groups.py add|add-member|close`, `portfolio_build.py`) accept that id as `--run-id` or from the environment variable `BA_RUN_ID`, re-enter the lock of their own run and leave it held for its owner to release (`ba_state.py unlock`). A lock held by a different run id is refused as before; a script started without a run id is its own run, takes the lock itself and releases it.
10. **Decisions are state.** Every decision that would be lost with the context is written into `decisions` when it is made: dismissed candidates, confirmed and rejected groups of Known Issues, code allocations of the registry import, conflict resolutions between sources, scope decisions, SME answers, finding routing.
11. **Resume protocol, first thing on every start:** read `state.json`; reconcile (rule 5); recompute input fingerprints (rule 6); print what is done, stale, blocked and next; continue from the first unit that is not `done`. Ask the user only when the plan itself cannot continue.
12. **Checkpoint around side effects.** Mark a unit `in_progress` before an external call or a write into a shared output (MCP batch, merge into the inventory, write into a story file), and `done` after it is verified.

## 4. Event line (run-log.jsonl)

One JSON object per line: `ts`, `runId`, `agent`, `unit`, `event` (`start | done | fail | retry | decision | warn | resume | takeover`), `attempt`, `durationMs`, `counts`, `inputHash`, `outputPath`, `errorClass`, `message`.

Log: every external call (MCP tool, script) with duration and outcome; every retry with its error class; every decision with its reason; every resume with what was found on disk; every subagent summary verbatim; every limitation.

Never log: secret values (same masking as the inventory), full SAIL bodies, raw responses (they stay in the raw folder).

## 5. Units per agent

| Agent | Unit (checkpoint) | Notes |
|---|---|---|
| Inventory | source detection; version check; each capture call group (with one saved raw file per call, skip a raw file already saved and valid); merge of sources; detection; each analysis batch; each cross-cutting pass; each merge of pass files; self-check; validation; outputs | Pass files per batch already exist; the ledger sits around them. |
| Inventory Coordinator, project level (own `state.json` under `registry/`) | registry import (`import:<APP>`, one unit per application); grouping of Known Issues (candidates, then confirmation); group self-check; registry workbook; Portfolio Index build; Portfolio Index workbook | Runs after all application inventories in scope are `done`. Under the project lock. Idempotent: an application already imported keeps its codes (`known-issue-handling.md`, section 9). |
| Story Writer | plan; each capability story group; each subagent batch (by type and epic); each cross-cutting pass; coverage pass; backlog | `stories/index.json` holds the story-id registry and a hash per story block. A story file is assembled from per-story blocks. |
| Verification | each check group on each scope (for example one dimension on one story slice); cross-application pass; report assembly | The report is assembled at the end from per-check result files, so partial results survive a crash. |

## 6. The tool: `tools/ba_state.py`

The contract is enforced by one standard-library script. Every agent calls it instead of writing the files by hand. Commands (all take `--dir <folder holding state.json>`):

| Command | Purpose |
|---|---|
| `init --dir D --agent A [--app APP] [--mode full\|change] [--takeover]` | create `state.json`, `run-log.jsonl`, `run.lock`; refuses a second live lock; `--takeover` only for a stale lock (30 minutes) and is logged |
| `plan --dir D --units units.json` | write the plan (once; a re-plan only when an input changed) |
| `unit --dir D --id U --status S [--output P] [--input-hash H] [--error-class C --error M]` | set a unit status; computes the output hash when `--output` is given |
| `reconcile --dir D` | resume protocol: verify every `done` unit's output and hash, mark failures `pending`, treat `in_progress` as not done, delete leftover `*.tmp` |
| `log --dir D --unit U --event E [--message M] [--counts JSON]` | append one event line |
| `decision --dir D --what W --why Y` | record a decision (dismissed candidate, confirmed group, code allocation, conflict resolution, finding routing) |
| `progress --dir D` | render `progress.md` from `state.json` |
| `unlock --dir D` | remove the lock at a clean end |
| `hash FILE` | print the input hash used for fingerprints |

All writes are atomic (temporary file, flush, rename). If the script is missing or fails, apply the rules by hand: write the temporary file with the Write tool and rename it with a shell move, compute hashes with the shell's hash command, keep `state.json` small, and say so in the run limitations.
