<!--
DRAFT for team discussion. Code-to-code variant (.NET or React source). See templates/code-repo/README.md and
docs/operating-model/04-delivery-flow.md (Other sources). For Appian sources use ../pull_request_template.md.
Select this template with ?template=code-to-code.md in the PR URL, or copy it over pull_request_template.md in
a repo that only receives code-to-code work.
The `migration` block is machine-readable: a required check validates it, and after merge a bot in
knab-team-work updates migration-map.json from it. Do not rename keys.
-->

## Ticket

SCRUM-123

## Migration

```yaml
migration:
  ticket: SCRUM-123
  lane: java                      # java | angular | qa   (qa = test-only PR, changes no target status)
  component: ""                   # business capability of the slice, for example capability:loan-approval
  contract: ""                    # contract.lock version this PR implements, or the external contract it calls; empty if none; a mismatch is tracked and never blocks
  units:                          # every unit this PR migrates, one entry each
    - unit: ""                    # unit id from slices.json: <kind>:<name>, for example flow:billing-example
      target: ""                  # path of the main target file in this repo (a test file for lane qa)
      state: complete             # complete | partial
      # note: ""                  # optional: what is still open when state is partial
```

<!--
unit kinds: endpoint | flow | ui-feature | shared-library. Examples: endpoint:POST /loans, flow:billing-example,
ui-feature:loan-form, shared-library:workflow-runtime. The id must exist in the app's slices.json. Only the top-level
entry point is named; the files it needed are the agent's decision and are not listed.

state: complete -> this unit's target in THIS repo is fully migrated and its tests pass; after merge the bot
                   sets that target to `migrated`. The unit becomes `migrated` when all its required lanes are.
state: partial  -> work remains; the target stays `in-progress`. Typical for foundation PRs and split PRs.
Marking the PR ready for review makes the bot set the targets to `in-review`.
lane: qa        -> parity or test-only PR. The bot records it but changes no target status. Parity results
                   (R4) are set separately and give `verified`.
Units owned by another slice or by a shared-library unit are NOT listed here; use them through their contract
or published version. A PR that lists a unit owned by another slice is rejected by the check.
-->

## Behaviour parity

<!-- Which requirement or feature ids (F-, R-) this PR covers, and which tests prove them. -->

- Features / requirements:
- Proving tests:
- Quirks reproduced as recorded (QK-...): none
- Deviations from the source (DV-...), each needs an approver: none

## Summary

<!-- What was done, in two or three lines. -->

## Open questions or follow-ups

<!-- Anything a later agent or person must know. Link open questions (Q-...) if raised. -->

## Checklist

- [ ] Branch name and PR title start with the ticket key (`SCRUM-123/java-...`)
- [ ] Every unit in the `migration` block belongs to this ticket in `slices.json`
- [ ] Existing target code and `migration-map.json` were checked before creating new classes
- [ ] Source behaviour is preserved; suspected source bugs are reproduced and recorded (QK-), not fixed
- [ ] Every intentional difference is listed in `deviations.md` with an approver
- [ ] Tests for the listed units pass locally and in CI; dependencies are simulated or stubbed, not live
- [ ] No secrets, credentials or client data in the diff (including values copied from source config)
