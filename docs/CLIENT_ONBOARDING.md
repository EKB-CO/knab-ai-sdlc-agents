# Client repository onboarding: headless pipeline

Scope: GitHub Actions on **Linux runners**, Jira, GitHub Copilot, dmtools-dart. Not covered: GitHub-Issues
loop, DIAL/fa providers, Jenkins (to be decided), non-Linux runners.

## Easiest path: ask the factory agent

Open the client repository in Copilot, select `ai-sdlc-factory-agent` and ask, for example:
"Onboard this repo to the knab pipeline, Jira project ABC, stack angular, vendored mode. Preview first."
The agent follows the `client-repo-onboarding` skill: inspects the repo, writes a values file, shows the dry run,
and writes files only after you confirm. It sets no secrets/variables and starts nothing.

## Manual path

```powershell
# Windows laptop; use scripts/install-pipeline.sh on macOS/Linux. Needs Python 3.
& scripts\install-pipeline.ps1 C:\path\to\client-repo --values factory.values.json --stack java --mode vendored --dry-run
```

`factory.values.json` keys are listed in `.github/skills/client-repo-onboarding/references/values-and-ownership.md`.
Minimal example: `{"jira_project": "ABC", "upstream_ref": "<reviewed sha of dmtools-agentic-workflows>"}`.

## Stacks

| `--stack` | Runners seeded | Status |
|---|---|---|
| `java` | `.dmtools/runners/java/*` (dev, bug, review, rework; Gradle, `java-developer`/`java-reviewer`) | Reference implementation, as in `workflow-engine-mini-java-dart` |
| `angular` | `.dmtools/runners/angular/*` (same legs, `npm,npx,node,ng`) | Preview: no generic headless Angular agent/skill yet; the existing `angular-developer` is Appian-specific and excluded from headless |

A new stack: add `templates/client-repo/stacks/<stack>.json`, `dmtools/runners/<stack>/`, `dmtools/instructions/<stack>/`.
`runners/generic/` (SM, recover-merged-pr) never changes per stack.

## Modes

- **vendored** (default): reusable workflows and a library subset are copied into the repo; stubs use `uses: ./.github/workflows/knab-*.yml`. No cross-repo access needed. Upgrade by re-running the installer after pulling the library; unmodified managed files update, modified ones are reported as conflicts.
- **referenced**: stubs call `owner/knab-ai-sdlc-agents/.github/workflows/knab-*.yml@<sha>` and fetch the library at the same SHA at run time. Needs the library repo to be shared with the client org's Actions.

## After install (all manual, in this order)

1. Set variables `DMTOOLS_VERSION`, `COPILOT_CLI_VERSION`, `AGENTS_VERSION` (tested pins), `JIRA_BASE_PATH`, `JIRA_EMAIL`, `COPILOT_MODEL`; secrets `JIRA_API_TOKEN`, `COPILOT_GITHUB_TOKEN`, `PAT_TOKEN`.
2. Fill `.github/instructions/ci-gate.instructions.md`; review `.dmtools/config.js` statuses and `runners/<stack>`.
3. Commit; run **Jira SM** manually with `dryRun=true`; check the rule list.
4. Set `JIRA_SM_ENABLED=true` (and `MERGE_TRIGGER_ENABLED=true` when ready); try one throwaway ticket.

Rollback: set `JIRA_SM_ENABLED=false`; remove the files listed in `.knab-pipeline-manifest.json`.

## Suggested starting pins (TBD, client review required)

Latest releases on 2026-12-14, see `scripts/pipeline/versions.env`. They are not validated by a live run yet.

```powershell
gh variable set DMTOOLS_VERSION --body v0.1.115
gh variable set COPILOT_CLI_VERSION --body 1.0.125
gh variable set AGENTS_VERSION --body agents-rel-20261214-044432
```

Re-check them on the client side before enabling `JIRA_SM_ENABLED`, and bump them deliberately (dry run first).
