# Reference: gaps found in the first test run

A simulated end-to-end run of one .NET application (3 slices, 10 tasks, 7 PRs) showed that the file model, the
ownership and dedup checks and the bot rules work together. It did not run real agents, Jira or CI, and the tools
named "to build" were stand-ins. Gaps to close before the pilot. A later run with the generic simulator ([knab-migration-sim](https://github.com/EKB-CO/knab-migration-sim)) repeated this on a different source and went on through UAT, a fix lane and a gap round; its `FINAL-STATUS.md` lists the newer findings.

1. **One root folder per migration.** The `net-to-java-migration` skill accepts the source, target and workspace
   only as paths relative to one project root (no `..`), and its headless adapter checks a digest of that whole
   root. Our model has three repos: the source, the code repo and `knab-team-work`. Use a dedicated parent folder
   per migration that holds exactly those three checkouts as siblings, with `migration.config.json` in the ticket
   folder and `paths.workspace` pointing at that ticket folder in `knab-team-work`. Never use a parent that also holds
   unrelated repos: they would be digested and any change in them would stop the run. Alternative: change the
   skill to accept paths relative to the config file.
2. **Acceptance is not visible in git.** For stages 00, 04 and 06 the worker writes `result.json` with
   `awaiting-approval`, and nothing rewrites it. With the headless adapter the real approval is a receipt in the CI
   control root, outside the repo. With local agents there is no control root at all. Either way anyone reading
   `knab-team-work` would see `awaiting-approval` forever. The **CI bot owns this**: it publishes a generated
   `stage-status.json` in the ticket folder (stage, accepted state, approver, time, artifact hash) next to
   `status.md`, in the generated paths it may already write to `main`, and the status generator reads it.
   - **Local agents (the default here):** the stage artifacts for 00, 04 and 06 are pushed as a PR (or commit) that
     the CODEOWNER approves, for example Eduardo for architecture and plan, Anton for intake. The bot reads that
     approval event and writes the entry, so the approver and time come from git and no one types "approved" into a
     chat session. If the artifacts change after approval, the hash no longer matches and the bot marks the stage
     `stale`.
   - **Headless adapter (later):** the bot reads the adapter's approval receipts instead and writes the same file,
     so the format does not change.
3. **A waived quality gate needs an explicit waiver.** If CRAP measurement is out of scope, stage 09 ends `blocked`
   by design. Waiving it needs a config change, which the adapter treats as a changed run identity (earlier receipts
   become invalid), and the validator accepts any tool name, so the gate can be bypassed. Add an explicit,
   human-approved waiver to the skill contract instead of a placeholder value.
4. **Jira has one assignee per story.** The java and QA lanes of one story have different owners. Use a sub-task per
   lane, or check the assignee only for the main lane and use the lane file for the others.
5. **Lane stage vocabulary.** The lane `stage` values in [Repositories and files](../02-repositories-and-files.md) (`inventory | stories | architecture |
   qa-baseline | dev | qa-parity | done`) were written for Appian. The net-to-java skill has stages 00-10 with human
   gates at 00, 04 and 06. Define the values per source type so `status.md` and the gates agree. Proposal: Appian keeps
   the list above. For code to code, the programme lane (SCRUM-1 in the test) uses the skill stage ids
   (`00-intake` ... `10-handover`), and the slice lanes use `dev`, `qa-parity`, `done`.
6. **Cross-slice task dependencies.** The skill's plan has tasks with `depends_on`, and tasks of one slice may need
   another slice's tasks (a flow needs the shared runtime). Put task ids and cross-slice dependencies in `slices.json`
   so `team-sync start` can set `blocked_by` automatically.
7. **Reconciliation R1 is Appian only.** R1 compares Anton's stories with Alina's discovery, which exist only for
   Appian. For code to code the source code is the reference: R3 is the source commit SHA, R4 is parity, and
   requirements (stage 03) take the place of stories. The guide's R1 to R4 text and the lane field `reconciliation`
   apply to Appian; code-to-code lanes use `n/a`.
8. **Where slicing happens in the net-to-java flow.** The skill's stages are 00 intake, 01 discovery, 02 inventory,
   03 requirements, 04 architecture, 05 test strategy and 06 plan. It does not mention slices or Jira stories, but
   the model needs them: slices are cut from the discovery and inventory output, reviewed by Eduardo and Anton, and
   Jira stories are created from them before development. In the test run slicing was inserted after stage 03 and
   before stage 04, so the architecture and the plan could refer to slice tickets and each plan task named the slice
   it belongs to. Treat this as the proposal: add a slicing step after stage 03 (script proposes, agent refines,
   Eduardo and Anton approve `slices.json`), and make the plan (stage 06) assign every task to a slice.

Details and the produced example files are in the test run's findings; secret scanning of `knab-team-work` is
tracked separately.
