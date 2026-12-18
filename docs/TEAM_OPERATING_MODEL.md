# Distributed team operating model for AI agents

> **Status: proposal for team review.** The guide is split into short pages. Sections marked **Exists** describe
> assets already in this repository; **To build** are the improvements this proposal asks the team to agree on.
> Work per person: [BACKLOG.md](BACKLOG.md). How to use the agents day to day: [TEAM_GUIDE.md](TEAM_GUIDE.md).

Everyone on the team (Appian, BA, architecture, QA, Java, Angular, DevOps and the AI Factory engineer) runs agents on
a local machine. **Jira holds the work, GitHub holds the artifacts, Jenkins gates delivery.**

## The idea in one page

1. **Chat context is disposable. Git holds artifacts and decisions. Jira holds work status.** No one depends on
   another person's session. An agent starts by reading files and ends by writing files.
2. **One team-work repository, separate code repositories.** `knab-team-work` is the single entry point: analysis,
   artifacts, tracking and shared material for every application, in a folder per application. All Appian
   applications migrate into one Java repo and one Angular repo (one module per application); .NET and React sources
   get their own repos. Code repos hold code only.
3. **One folder per Jira ticket** (`apps/<app>/PROJ-123/`) with per-lane files and a generated `status.md`.
4. **Identify everything by a stable key** (an Appian object UUID; a unit id for .NET and React) so agents look
   things up instead of guessing. This removes most duplicate work and saves tokens.
5. **Check ownership before you work.** Ownership is the Jira assignee plus the lane file owner, checked by
   `team-sync start`. No lease or claim files; git settles the rare race.
6. **Two independent analyses, then a reconciliation** (Appian): discovery and BA analysis run separately and a
   reconciler compares them. QA starts only from reconciled scope.
7. **Track, do not block, where time matters.** Contract differences are recorded as discrepancies and never stop an
   engineer or an agent.

## Pages

| Read this | When you want to know |
|---|---|
| [1. Roles, backups and profiles](operating-model/01-roles-and-profiles.md) | who does what, who covers whom, which agents each person installs |
| [2. Repositories and files](operating-model/02-repositories-and-files.md) | the three layers, the team-work folder layout, lane files, which file is for whom, code repos and contracts |
| [3. Working in a session](operating-model/03-working-in-a-session.md) | ownership, `team-sync start` and `finish`, hooks, how changes land |
| [4. Delivery flow](operating-model/04-delivery-flow.md) | the end-to-end flow, slicing into tickets, .NET and React differences |
| [5. Appian analysis and QA reconciliation](operating-model/05-analysis-and-qa-reconciliation.md) | reconciling BA and discovery (R1), QA coverage and parity (R2 to R4), discrepancy records |
| [6. Preventing duplicate work](operating-model/06-no-duplicate-work.md) | `migration-map.json`, who writes which status, shared applications, the PR template |
| [7. After migration](operating-model/07-after-migration.md) | environments, UAT, defects, fix lane, gap rounds, when an application is fully migrated |
| [8. Jira setup](operating-model/08-jira.md) | issue types, labels, status mapping, slice to Jira correlation |
| [9. Rollout and decisions](operating-model/09-rollout-and-decisions.md) | phases, token savings, decisions still open |

**Reference** (details you only need sometimes):
[profile mapping](operating-model/reference/profile-mapping.md),
[which file is for whom (diagram)](operating-model/reference/file-groups.md),
[first test run gaps](operating-model/reference/test-run-gaps.md),
[example files](operating-model/reference/example-files.md),
[improvement ids](operating-model/reference/improvement-ids.md).

## Where to start

| You are | Read |
|---|---|
| New to the team | this page, then [4. Delivery flow](operating-model/04-delivery-flow.md) |
| BA or Appian analyst | 5, then 6 (statuses) and 4 (slicing) |
| Architect | 2, 4, 6, 7 |
| Java or Angular developer | 3, 2 (code repos), 6 (PR template) |
| QA | 5, 7 |
| DevOps | 2 (code repos), 7 (environments), 8 |
| Maintainer (library, CI, tooling) | 1, 3, 6, then the [improvement ids](operating-model/reference/improvement-ids.md) |

## Terms used everywhere

| Term | Meaning |
|---|---|
| Slice (`SL-<app>-NNN`) | a ticket-sized, testable chunk of work; one Jira story |
| Unit | for .NET and React, the top-level entry point a slice owns (for example `flow:billing-example`) |
| Lane | one role's part of a slice: `ba`, `architecture`, `qa`, `java`, `angular`, `fix`; one Jira sub-task and one lane file |
| `migration-map.json` | the state of every object or unit: `planned` to `accepted` ([statuses](operating-model/06-no-duplicate-work.md#who-updates-migration-mapjson)) |
| R1 to R4 | reconciliation points: discovery vs stories, stories vs scenarios, source baseline, parity |
| `QK-`, `DV-`, `KI-`, `RK-` | quirk reproduced from the source, approved deviation, known issue, risk |
| Round | 1 = first migration; 2 and later = gap rounds |
