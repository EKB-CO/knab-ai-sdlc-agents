# Working in a session: ownership, start and finish

Nothing here is hand-edited. Agents call one script, `team-sync`, which performs fixed git operations. There are no
leases or claim files: ownership is visible in Jira and in the lane file, and git settles the rare race.

## Who owns what

- **Ownership is the Jira assignee plus `owner` in `lanes/<lane>.md`.** The unit is `ticket:lane`
  (`PROJ-123:java`, `PROJ-123:angular`, `PROJ-123:qa`), so Java and Angular work in parallel on one ticket. The
  assignee of the lane's Jira sub-task is checked ([Jira setup](08-jira.md)).
- **Shared objects** are claimed by the `in-progress` entry that `team-sync start` writes to `migration-map.json`
  and pushes to `main`. If two people push at once, git rejects the second push, `team-sync` rebases and repeats
  the lookup, which now shows the object as taken (compare-and-set with no extra mechanism). The lookup and the
  status lifecycle are in [Preventing duplicate work](06-no-duplicate-work.md).
- **Known limit.** Jira cannot assign atomically, so two people can assign themselves; the second assignment is
  visible and the start-up warning catches it. Fine for a team of eleven; add real claims only if duplicated work
  shows up.
- **Releasing or taking over** is done with `team-sync release PROJ-123 --lane java --reason "..."` (or
  `--reassign <person>`), so the JSON is schema-checked and the reason is logged. Then change the Jira assignee. A
  hand edit is allowed; CI validates it after the push.
- **Stale work is reported, not expired.** CI lists every `in-progress` entry with no PR and no lane-file change for
  5 working days under "Stale" in `portfolio/STATUS.md`; the lead decides whether to release it.
- **`run.lock`** stays (local, git-ignored): it stops two sessions on the same checkout.

## Start and finish

`team-sync start` and `team-sync finish` are short deterministic scripts, not agents holding a conversation, so they
cost no tokens. The coding agent runs `start` first and `finish` last, in one session: `start`, the Java or Angular
work, the PR, `finish`. `team-sync` is a different tool from the coding agent.

```mermaid
sequenceDiagram
  autonumber
  participant P as Team member
  participant H as Hooks (.github/hooks/team-sync.json)
  participant TS as team-sync scripts
  participant CA as Coding agent (Java or Angular)
  participant TW as knab-team-work (main)
  participant CR as Code repo (backend or frontend)
  participant JI as Jira
  participant BOT as CI bot
  P->>CA: open session in the code repo on the PROJ-123 branch
  rect rgb(235, 245, 255)
  Note over H,TW: sessionStart hook: team-sync start
  H->>TS: start (ticket from the branch name, lane from config)
  TS->>TW: git pull
  TS->>JI: read ticket, status and assignee
  TS->>TW: read lanes/*.md and the object-index.json lookup
  TS->>TW: register in-progress in migration-map.json (direct push, retry on conflict)
  TS-->>H: write marker file: ok, or refused with the reason
  TS-->>CA: print the context pack (summary first, details only if needed)
  end
  rect rgb(255, 245, 235)
  Note over H,CA: preToolUse hook: team-sync check
  CA->>H: about to edit a file or run a command
  H-->>CA: deny with the reason while the marker is missing or refused
  CA-->>P: report the refusal and stop, a person decides
  end
  CA->>CR: write code and tests, open PR with the migration block
  rect rgb(235, 255, 240)
  Note over H,JI: sessionEnd hook: team-sync finish
  H->>TS: finish (PR found from branch and ticket key)
  TS->>TW: update lane file and handoffs, add PR link (direct push)
  TS->>JI: short comment with links
  Note over TS: no PR yet: exit 0, change nothing, run again later
  end
  CR->>BOT: PR ready for review, merged, reverted
  BOT->>TW: set in-review, migrated, needs-rework (direct push)
  TW->>TW: CI regenerates STATUS.md and object-index.json
```

- **`start` is a gate for ownership.** It exits non-zero when the ticket or lane is owned by someone else, or a
  converting unit is already `in-progress`, `in-review`, `migrated`, `verified` or `accepted`. The exception is the
  `fix` lane: a Bug or Gap ticket that names the unit may reopen it ([After migration](07-after-migration.md)). On
  refusal the agent stops and asks the human; an override needs a logged reason from a person. On success it prints
  the context pack (`status.md` first). Contract differences never refuse a start
  ([Repositories and files](02-repositories-and-files.md#code-repositories-and-parallel-lanes)).
- **`finish` runs after the PR is raised.** It records the PR link in the lane file, writes the handoff and posts a
  short Jira comment. It finds the PR from branch or ticket key, takes no hand-typed links, works from files and git
  only (so it can run from any session, later) and is safe to run twice. A forgotten `finish` is not fatal: the bot
  still sets `in-review`, `migrated` and `verified`; only the lane update, handoff and comment are missing.
- **The bot owns PR-driven statuses.** A PR is reviewed and merged long after the session ends, so `in-review`,
  `migrated` and `verified` come from the CI bot reacting to PR events, never from `team-sync`.
- **Wiring.** The `core` profile's common instructions tell every agent to run `start` first and `finish` last,
  which works in any client. Where hooks are supported the code repo also ships `.github/hooks/team-sync.json`:
  `sessionStart` runs `start` and writes a marker; `preToolUse` runs `check`, which denies edits and commands while
  the marker is missing or holds a refusal (this makes `start` a real gate); `sessionEnd` runs `finish`. The hook
  file only calls the scripts; all rules stay in `team-sync`. Hook event names follow GitHub Copilot CLI and must be
  checked against its current docs before the template is published.
- **Access.** `start` and `finish` run against the `knab-team-work` checkout (a sibling of the code repo, push access
  needed). The Jira token comes from the environment, never from files.

## How changes land in `knab-team-work`

The repo holds no code, so working data is pushed directly to `main` by `team-sync` and the bot. `team-sync`
validates JSON against its schema first and CI checks after each push. Files that define the plan (`slices.json`,
`scope-map.json`, `apps.json`, a new `catalog.json`, `.github/`, schemas, CODEOWNERS) go through a PR with
auto-merge once CI is green and the CODEOWNER (Eduardo or Anton) approved.

## Conflict-free by design

- One owner per path (CODEOWNERS); changes inside your own path auto-merge when CI is green, so a time-zone gap
  does not wait on a reviewer.
- One log file per run id; generated files are produced by CI and never edited or merged by hand.
- `KI-` and `RK-` codes have a single allocator (CI or the BA owner).
- Decisions and open questions go in files and Jira. Session transcripts stay local.
- **Tiered context** (the main token saver): `status.md`, then app and component summaries, then full artifacts.
  Agents do not read downward unless the ticket needs it.

**Reused today:** the state ledger with input hashes, atomic writes and reconcile-on-resume
(`appian-ba-analysis/agents/shared/run-state-and-logging.md`) and the `.conversion/<slice>/` state and approval gates
(`conv-state`). **Gap:** `run.lock` is local and does not protect work across machines; the Jira assignee and lane
owner cover people, and git settles shared-object races.
