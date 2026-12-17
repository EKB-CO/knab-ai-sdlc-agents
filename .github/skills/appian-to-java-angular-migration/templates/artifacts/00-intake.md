# Intake

## Scope
- Appian application(s) in scope (name, UUID or prefix):
- Out of scope (objects, sites, portals, integrations):
- Unused-object policy (`scope.*` in `migration.config.json`): propose unreferenced and dead-transitive objects for exclusion? (`excludeUnreferenced`), any class excluded without review (`autoExcludeClassifications`, default none), types always reviewed by a person (`alwaysReview`), include uncertain objects (`includeUncertain`), entry points Appian cannot see such as external API callers or manually run process models (`extraRoots`, by name/UUID). Discovery has not run yet, so this records the policy only; the exclusion list is confirmed at stage 02 and ratified at stage 04.
- Reason for migration / success definition:

## Source access (read-only)
| Item | Decision | Notes |
|---|---|---|
| Appian version / environment (name only, no secrets) | | |
| Dev MCP available (design-time, read-only) | yes / no | primary discovery connection |
| Appian MCP Server (runtime reference checks) | yes / no | optional; exposed objects only |
| Browser capture available (authenticated site session) | yes / no | auth state file stays outside git |
| Least-privilege, read-only Appian account | confirmed / missing | no personal credentials in files |
| Isolated test environment for state-changing checks | yes / no | otherwise record validation gaps |
| Raw exports (`.sail`, application package) available | yes / no | |
| CSS Profile exported to `<workspace>/appian/source/css-profile.txt` | yes / no / n.a. | |

## Source snapshot
- Application size tier guess (small < 15, medium 15-75, large 75+ objects):
- Sites / portals / major record types:
- Existing Appian tests and documentation:
- Custom plug-ins / unsupported capabilities known up front:

## Target decisions
| Item | Decision | Source (human / default / assumption) |
|---|---|---|
| Java version | 21 | default |
| Framework | Spring Boot 3 | default |
| Build tool | Gradle (committed Wrapper) | library standard |
| Angular version / style | 18+ standalone | default |
| Appian Style Library path | | `knab-appian-style-library` checkout |
| Database / persistence | | |
| Authentication target (OIDC / JWT / session) | | |
| Architecture mode | conformance (approved reference) / design (no reference yet) | |
| Approved target architecture reference (path/link, version, owner, sign-off date) | | binding for stages 04-07 |
| Requirements stage (03) | enabled / skipped | |
| Migration style | lift-and-shift (bugs reproduced) | default |

## Architecture constraints
(none) or list. Each constraint states what it forces.

## Infrastructure
- Target platform / IaC / CI:
- Data stores and external services:
- Environments:

## Non-functional needs
Performance, availability, security, compliance, data volume.

## Behaviour reference
- Which Appian behaviour can be observed (tests, runtime MCP, captures, users)?
- Test data available / synthetic data approach:

## Approval gates
Stages requiring approval (default 00, 04, 06):

## Open questions
| ID | Question | Impact | Owner |
|---|---|---|---|
| Q-001 | | | |
