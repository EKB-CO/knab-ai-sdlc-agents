# Feature inventory

## Summary
Counts by type and status. Largest and riskiest features. Open questions.

## Features
| ID | Name | Type | Component | Complexity | Status | Appian objects | Detail |
|---|---|---|---|---|---|---|---|
| F-001 | | site-page / record-view / action / process / integration / report / web-api | | M | confirmed | | 02-inventory/features/F-001.md |

## Cross-cutting features
| ID | Name | Applies to |
|---|---|---|
| | security groups and roles, navigation shell, branding | |

## Completeness check
### Entry points (sites, portals, web APIs, scheduled processes, record actions)
| Entry point (from `appian/discovery/inventory.json`) | Feature |
|---|---|

### Scope register (from `appian/discovery/scope-candidates.json`)
Every non-container object is traced to a feature above, or carries a scope decision here. Bulk-confirm by classification and component; review `UNCERTAIN` objects and `alwaysReview` types one by one. No scope may stay `PENDING`.

| Classification | Type | Component | Count | Proposed | Decision (IN_SCOPE / EXCLUDED) | Reason / evidence | decisionRef | Decided by |
|---|---|---|---|---|---|---|---|---|

| Object (UNCERTAIN or alwaysReview) | UUID | Type | Classification | Risk signals / evidence | Decision | decisionRef | Decided by |
|---|---|---|---|---|---|---|---|

Objects used as shared libraries (not tied to one feature) stay `IN_SCOPE`: list them here with reason `shared rule`.
## Open questions
| ID | Question | Features | Impact | Proposed default | Owner |
|---|---|---|---|---|---|
| Q-001 | | | | | |
