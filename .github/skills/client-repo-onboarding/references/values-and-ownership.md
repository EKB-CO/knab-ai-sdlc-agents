# factory.values.json and file ownership

## Values (JSON, all strings)

| Key | Required | Default | Meaning |
|---|---|---|---|
| `jira_project` | yes | | Jira project key, used in the SM JQL and the rework signal |
| `base_branch` | no | `main` | PR base branch |
| `runs_on` | no | `ubuntu-latest` | Linux runner label, or a JSON array such as `["self-hosted","linux"]` |
| `ci_workflow_name` / `ci_workflow_file` | no | `CI` / `ci.yml` | The project's PR pipeline (display name and file) |
| `ci_required_contexts` | no | `test` | Check names that must be green (sm-kicker) |
| `build_command` | no | placeholder | Shown in the generated ci-gate instruction stub |
| `status_in_progress`, `status_in_review`, `status_in_rework`, `status_ready_for_testing` | no | Jira defaults of the reference | Written to `.dmtools/config.js` and the SM rules |
| `status_ready` | no | `'To Do', 'Ready For Development'` | Quoted, comma separated statuses that start development |
| `upstream_ref` | for merge-trigger / sm-kicker | | Reviewed SHA of `IstiN/dmtools-agentic-workflows`; stubs are skipped without it |
| `library_repository`, `library_ref` | referenced mode | | `owner/knab-ai-sdlc-agents` and a pinned SHA |
| `library_path` | no | `.knab-agents` | Where the library (or its vendored subset) lives in the repo |
| `java_version`, `java_cache`, `preflight_skills`, `preflight_agents`, `exclude_assets`, `runners_dir` | no | from `templates/client-repo/stacks/<stack>.json` | Stack defaults, overridable |

## Ownership

| Path in the client repo | Class | Behaviour |
|---|---|---|
| `.github/workflows/knab-*.yml` (vendored mode) | managed | updated while unmodified |
| `.knab-agents/**` (vendored library subset, factory-only assets excluded) | managed | updated while unmodified |
| `.dmtools/runners/generic/*`, `.dmtools/js/*` | managed | updated while unmodified |
| `.github/workflows/{jira-teammate,jira-sm,jira-rework-signal,merge-trigger,sm-kicker}.yml` | seed | project-owned (triggers, schedules) |
| `.dmtools/config.js`, `.dmtools/runners/<stack>/*`, `.dmtools/instructions/<stack>/*` | seed | project-owned |
| `.github/instructions/ci-gate.instructions.md` | seed, only if absent | project-owned |
| `.knab-pipeline-manifest.json` | tool bookkeeping | commit it; it enables safe updates |

Vendored mode: the committed `.knab-agents/` replaces the ignored checkout the older setup used; remove
`.knab-agents` from `.gitignore`. Referenced mode fetches the library at the pinned SHA at run time.
