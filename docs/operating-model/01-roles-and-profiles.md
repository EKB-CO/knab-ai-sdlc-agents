# Roles, backups and profiles

Team: Alina and Ievgen (Appian), Anton and Aykui (BA), Eduardo (solution architect), Oleksii and Oleksandr (QA),
Mindia, Gaziz and Natan (Java), Norbert and Stefan (Angular), Alen (DevOps), Svetlana (AI Factory engineer).

**Who "Maintainers" and "DevOps" are.** In the [improvement ids](reference/improvement-ids.md), **Maintainers** means Svetlana:
the agent library, its CI and the agentic tooling (`team-sync`, schemas, generators, the PR bot, the Jira script,
hooks, profiles). **DevOps** means Alen: Jenkins, environments (dev, test, prod), merge queues, builds per module
and promotion. The work list per person is in [BACKLOG.md](../BACKLOG.md).

**Backups for single-person roles.** Every approval or review that one person owns has a named backup, so
an absence or a time-zone gap does not stop the flow. The backup is listed in CODEOWNERS next to the owner
and may approve alone.

| Role | Owner | Backup |
|---|---|---|
| Solution architect (contracts, ADRs, plan, slice and scope-map sign-off) | Eduardo | Mindia (Java lead) |
| Appian discovery and analysis | Alina | Ievgen (Appian expert) |
| Business analysis (stories, KI/RK allocation, scope map) | Anton | Aykui (BA) |

The source Appian applications are **frozen**: they get no releases during the migration. The export taken at
analysis time is the source baseline for the whole migration (its hash is recorded in `catalog.json`).

**Role profiles (Exists: `scripts/install-local-assets`, manifests in `.github/profiles/`).** Each person
installs only the agents and skills for their role. This reduces what is loaded per session and so the
tokens spent. Usage is in the [team guide, Option C](../TEAM_GUIDE.md#option-c-only-your-roles-agents-role-profiles):
`install-local-assets -Scope Repository -RepositoryPath <repo> -Profile qa` (PowerShell) or
`install-local-assets.sh repository <repo> --profile qa`. Instructions are installed at repository scope only.

| Person | Profile |
|---|---|
| Everyone | `core` (installed together with the role profile) |
| Alina, Ievgen | `appian-analysis` |
| Anton, Aykui | `ba` |
| Eduardo | `architecture` |
| Oleksii, Oleksandr | `qa` |
| Mindia | `java-dev`, plus `architecture` as Eduardo's backup |
| Gaziz, Natan | `java-dev` |
| Norbert, Stefan | `angular-dev` |
| Alen (DevOps) | `architecture` (holds `devops-engineer`, `iac.instructions.md`, `github-actions-sdlc-pipeline`); to confirm with Alen |
| Svetlana (library maintainer, AI Factory) | `factory` (local-only, never installed on headless workers) |

The complete agent and skill list of every profile, and the dependencies added to each, is in
[Profile mapping](reference/profile-mapping.md).

**Keep the mapping complete.** The profile manifests are data files in this repo (`.github/profiles/<name>.profile`,
one `agent:`, `skill:` or `instruction:` entry per line). `scripts/validate-catalog.py` (the CI check) fails when
any agent or skill under `.github/` is not listed in at least one profile, so a new asset such as
`net-to-java-migration` cannot be left out again. It also fails on a name in a profile that does not
exist, and on a **missing dependency**: an agent that names a skill, or a skill that links a sibling skill,
that the profile does not install. Profiles are assumptions to review with each owner. Eduardo, for example,
may also want `appian-discovery` read-only.

**The generic orchestrator is not in any role.** The agent `appian-to-java-angular-migration` comes from the original
custom folder and is too generic to use day to day. It stays in the repository for history, in the opt-in
`legacy` profile (`--profile legacy`). Role profiles no longer list it, so it does not pull `java-best-practices`
and its stage agents into the BA, Appian and Angular roles. Its skill of the same name is still part of the
roles whose agents invoke it.

Anyone can add an agent from outside their profile when needed. Role selection never grants
approval, merge, deployment or credential authority.
