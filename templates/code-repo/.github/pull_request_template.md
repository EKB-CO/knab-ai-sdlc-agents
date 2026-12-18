<!--
DRAFT for team discussion. See templates/code-repo/README.md.
Appian sources only. For .NET or React sources use PULL_REQUEST_TEMPLATE/code-to-code.md.
Fill in every section. The `migration` block is machine-readable: a required check validates it,
and after merge a bot in knab-team-work updates migration-map.json from it. Do not rename keys.
-->

## Ticket

PROJ-123

## Migration

```yaml
migration:
  ticket: PROJ-123
  app: ""                         # Appian application = module this PR changes, for example loan-app
  lane: java                      # java | angular | fix
  round: 1                        # 1 = first migration; 2+ = gap round
  fixes: []                       # Bug or gap ids this PR closes; objects may be [] for a `change` ticket
  component: ""                   # entry-point UUID of the component this slice belongs to
  contract: ""                    # contract.lock version this PR implements, for example v1.2; optional, a mismatch is tracked and never blocks
  objects:                        # every Appian object this PR migrates, one entry each
    - uuid: ""                    # Appian object UUID, must exist in the app's catalog.json
      target: ""                  # path of the main target file in this repo
      state: complete             # complete | partial
      # note: ""                  # optional: what is still open when state is partial
```

<!--
state: complete  -> this object's target in THIS repo is fully migrated and its tests pass; after merge the bot
                    sets that target to `migrated`. The object becomes `migrated` when all its required lanes are.
state: partial   -> work remains; the target stays `in-progress`.
Marking the PR ready for review makes the bot set the targets to `in-review`.
Objects owned by shared-common or another slice are NOT listed here; use them through their contract.
-->

## Summary

<!-- What was done, in two or three lines. -->

## Open questions or follow-ups

<!-- Anything a later agent or person must know. Link discrepancy ids (DSC-...) if raised. -->

## Checklist

- [ ] Branch name and PR title start with the ticket key (`PROJ-123/java-...`)
- [ ] Every object in the `migration` block exists in the `catalog.json` of `app`
- [ ] The diff changes only the module of `app` (shared root files are a separate PR)
- [ ] For `lane: fix`: a scenario was added or corrected that would have caught the defect
- [ ] No object is listed that another slice owns (checked in `slices.json`)
- [ ] Tests for the listed objects pass locally and in CI
- [ ] No secrets, credentials or client data in the diff
