---
# DRAFT example. Written only through `team-sync finish`. PROJ-101/status.md is generated from the lane files.
ticket: PROJ-101                # Jira story of the slice (folder name); resolved to the slice through slices.json jira.story
slice: SL-loan-app-001          # stable slice id from slices.json
subtask: PROJ-106               # Jira sub-task of this lane (slices.json jira.subtasks.java); team-sync start checks its assignee
lane: java                      # ba | architecture | qa | java | angular | fix
stage: dev                      # inventory | stories | architecture | qa-baseline | dev | qa-parity | uat | done
round: 1                        # 1 = first migration; 2+ = gap round
owner: mindia
component: a1b2c3d4-0001-4000-8000-000000000001
owns:
  - a1b2c3d4-0001-4000-8000-000000000001
  - a1b2c3d4-0001-4000-8000-000000000004
  - a1b2c3d4-0001-4000-8000-000000000005
  - a1b2c3d4-0001-4000-8000-000000000006
reconciliation: reconciled      # open | in-review | reconciled
blocked_by: []
links:
  jira: https://<jira>/browse/PROJ-101
  prs:
    - appian-backend#41       # merged
    - appian-backend#44       # open
updated: 2026-12-16T08:05:00Z
---
## Summary

Domain, eligibility and the limit constant are migrated and merged. The submit process (persistence) is in
progress in #44.

## Open questions

- Draft retention for rejected applications (see handoffs/ba-to-qa-001.json).
