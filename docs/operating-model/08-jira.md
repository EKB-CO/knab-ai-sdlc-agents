# Jira setup

> **Status: proposal.** What can be configured depends on the project type and on who has admin rights
> (decision 16 in [Decisions](09-rollout-and-decisions.md)). Open **Project settings**. A team-managed project says so in the sidebar, and
> there the project admin can add issue types and statuses. In a company-managed project, statuses, issue types,
> custom fields and link types need a Jira administrator.

The design works with Jira's defaults and needs no admin changes. Everything Jira cannot hold is in the lane
files in git. Admin changes are optional improvements.

| What | Who can set it up | How we use it |
|---|---|---|
| Issue types Epic, Story, Sub-task, Bug | exist by default | Epic = component (entry point), Story = slice, Sub-task = lane (java, angular, qa), Bug = defect (13.2) |
| Gap issue type | admin (company-managed) or project admin (team-managed) | optional. Without it, a Gap is a Story with the label `gap` |
| Labels | anyone, no admin | `lane-java`, `lane-angular`, `lane-qa`, `lane-fix`; `round-2`, `round-3`; `gap-missed`, `gap-misinterpreted`, `gap-deferred`; `defect-parity`, `defect-quirk`, `change`; `found-dev`, `found-uat`; `slice-SL-<app>-NNN` on every story and sub-task of a slice ([Slicing](04-delivery-flow.md#from-the-whole-application-to-ticket-sized-slices)). Scripts set labels from a fixed list, so there are no typos |
| Components | project admin | one per Appian application (`loan-app`, `shared-common`), the same as the module name, for filters and boards |
| Fix versions | project admin | UAT drop or wave (`uat-2027-01`) |
| Link types `blocks`, `relates to`, `duplicates`, `clones` | exist by default | `blocks` = `blocked_by` in the lane file; `relates to` = Bug or Gap to the original story; `duplicates` = a semantic duplicate (B7) |
| Statuses and workflow | admin (company-managed) or project admin (team-managed) | keep the defaults To Do, In Progress, In Review, Done. Only if admin is available, add `UAT` and `Reopened` |
| Custom fields (UUID, round) | admin | not needed. UUIDs live in the repo, and each ticket links to its ticket folder |
| Automation rules | project admin (Jira Cloud) | optional, for example to close the Story when all its sub-tasks are Done |
| API token for `team-sync` | each person, from their own Atlassian account | environment variable, never in files |

**Status mapping** (scripts move the status, and people assign and comment):

| Jira | Sub-task (lane) | Story (slice) | Epic (component) |
|---|---|---|---|
| To Do | `planned` | no lane started | |
| In Progress | `in-progress` (set by `team-sync start`) | any lane in progress | any slice in progress |
| In Review | `in-review` (set by the bot) | | |
| Done | `verified` | all lanes `verified` | every object `accepted` (UAT) |

- **One direction.** Scope, links, labels and status go from the repo to Jira, written by `team-sync`, the bot
  and the slice script (S3). If a person moves a status by hand, the next sync reports the mismatch in
  `STATUS.md` and does not overwrite it.
- **One assignee per story** ([First test run gaps](reference/test-run-gaps.md), item 4). The Story assignee is the main lane owner, and each lane
  sub-task has its own assignee. `team-sync start` checks the sub-task of its lane, found in
  `slices.json` (`jira.subtasks.<lane>`).
## Slice to Jira correlation

A slice exists before its Jira story does, and a Jira key can change (for example when a ticket moves project). So the
slice has an id of its own and the Jira keys are attributes of the slice, kept in its `jira` block in `slices.json`.

- **Slice id.** `SL-<app>-NNN` (for example `SL-loan-app-001`), allocated by the slicer, never reused.
  `migration-map.json`, `object-index.json`, `ownedBySlice` and `dependsOnSlices` use this id.
- **`jira` block.** Empty when the slicer writes it. After approval the Jira script (S3) creates the story under the
  component's epic and one sub-task per lane, then writes back `jira.story`, `jira.subtasks.<lane>`, `jira.related`
  (Bug and Gap tickets), the label `jira.label` (`slice-SL-loan-app-001`, also set on the Jira issues so you can
  search from Jira to the slice), and `syncedAt` plus `syncedHash` (a hash of what it wrote).
- **The epic is not repeated.** It comes from `scope-map.json` (`jiraEpic` of the slice's component).
- **No slice status field.** Slice status is derived from the lane files and `migration-map.json` and shown in
  `STATUS.md`.
- **People and PRs use the Jira key.** Ticket folders, branches, PR titles and the PR migration block use the story
  key; CI resolves it to the slice through `jira.story`. A lane file records `ticket`, `slice` and its `subtask`.
- **No work before the story exists.** `team-sync start` refuses a ticket that is not the `jira.story` of an approved
  slice (or a Bug or Gap linked to one, see [After migration](07-after-migration.md)).
- **Bugs, gaps and rounds.** `team-sync start --lane fix` adds the Bug or Gap key to `jira.related` of the slice that
  owns the object. A gap slice carries `round: N` and the gap ids in `gaps` and starts with an empty `jira` block.
- **Drift check.** A nightly CI job compares Jira with `syncedHash` and lists every mismatch in `STATUS.md` under
  "Jira drift" without overwriting (a story edited, split or deleted in Jira, a missing lane sub-task, a `slice-`
  label that no slice lists). If a story is split in Jira, the slices are split by a `slices.json` PR and S3 links
  the new stories.
