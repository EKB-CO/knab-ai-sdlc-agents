# Appian BA analysis (inventory, user stories, verification)

Team-usable agents that analyse an Appian application **before** it is migrated to Java + Angular:
they produce an evidenced, technology-neutral baseline for the migration pipeline and for the later
documentation and test-verification phases. Interactive only; **not part of headless runs**
(all assets are in `.github/headless-excluded.txt`). Installed by the normal
`scripts/install-local-assets` user/repository scopes; nothing extra to install.

Imported from the Appian analysis package V3.0 (status there: mini-tested, **not yet run on real
data**). The framework files live in the skill
[appian-ba-analysis](../../.github/skills/appian-ba-analysis/SKILL.md); the agents are thin Copilot
entry points that load it.

| Step | Agent | Output |
|---|---|---|
| 1 Inventory (up to 100 objects / 5 batches) | `appian-inventory` | `inventory.json` (schema 3.0), `inventory.xlsx` |
| 1 Inventory (larger) and Phase G | `appian-inventory-coordinator` | same, plus project Known Issue registry and Portfolio Index |
| 2 User stories (types A capability, B behavior, C data, D integration) | `appian-stories-coordinator` | story backlog per application |
| 3 Verification (RVA) | `appian-verification-coordinator` | findings routed back, manual-review sample |

Subagents are started by these coordinators and are not meant to be picked directly.

## Run it

1. Install (`scripts/install-local-assets`, user or repository scope), then restart the client.
2. Create a project folder **outside** the library and your application repo (it holds exports,
   run output and registry), then follow `RUN-SEQUENCE.md` in the skill: `ba_project.py init/check`,
   inventory per application, Phase G, stories, RVA, loop on findings.
3. Python 3.9+ is needed for the tools; Excel outputs need `openpyxl` and `XlsxWriter`.
4. MCP (optional, read-only): configure the Appian Dev MCP server as `appian` (the vendor package is
   not bundled and no credentials are included). Without it, an extracted application export is enough.

## Relation to the migration pipeline

Deliberately separate. This pipeline and the [appian-to-java-angular](../appian-to-java-angular/README.md)
agents (`appian-discovery`, `appian-analyser`, `business-analyst`, `appian-migration-reviewer`) analyse the
same Appian source independently, to give the team two different angles on it. They share no artifacts, do not
read each other's output and are not wired into one stage contract: this one writes `inventory.json`, the
registry and stories under `<PROJECT>/`; the migration pipeline writes under its own `<workspace>/appian/`.
Compare their results by hand where useful; differences are findings, not defects of either. Do not make
one a prerequisite of the other without a team decision.

## Known limits

- Not run on real data yet; sample inputs and the mini-test fixtures are not bundled, so
  `v3_selftest.py` skips those tests.
- The role files keep Claude-style `tools:` front matter and `Agent` wording; the flat agents
  override them with Copilot tool lists and `agents:` delegation. Check discovery and subagent
  delegation in your client.
- Only the Appian stack plug-in exists for verification.
