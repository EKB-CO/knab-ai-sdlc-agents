# Parity report

- Date:
- Commit:
- Summary: n features, n proven, n proven with deviation, n unproven

## Feature parity
| Feature | Appian objects | Component | Task(s) | Evidence method | Tests | Status | Notes |
|---|---|---|---|---|---|---|---|
| F-001 | | C-001 | | baseline tests / runtime fixtures / capture diff | | proven | |

## Excluded objects
Objects left out of the migration by an approved scope decision (`scope: EXCLUDED` in `appian/discovery/scope-candidates.json`), so the client can decommission them in Appian later. An excluded object that a feature still references blocks handover.

| Type | Count | Reason (evidence) | Approved by (decisionRef) |
|---|---|---|---|

## Deviations and lift-and-shift quirks
| ID | Feature | Appian behaviour | Target behaviour | Reason | Approved by |
|---|---|---|---|---|---|

## Open items and accepted risks
| Item | Type | Owner | Notes |
|---|---|---|---|

## Architecture reconciliation
Differences between the approved design and what was built; documents updated.

## Quality summary
Coverage, CRAP, format, visual verdicts; link to `09-quality/quality-report.md`.

## Known bugs carried over (`bugs-to-fix.md`)
Count and link.

## Follow-up recommendations
Outside the migration scope.
