---
name: client-repo-onboarding
description: Onboard a client repository to the knab headless pipeline (GitHub Actions on Linux runners, Jira, Copilot, dmtools-dart). Inspects the repo, fills a factory values file, previews then runs the ownership-safe pipeline installer for a chosen stack (java, angular) and mode (vendored or referenced), and hands off the variables/secrets checklist. Local use only; never executes the factory.
---

# Client repository onboarding

Use when a team member asks to set up, refresh or extend the headless factory in a repository.
Run only in local Copilot; the installer writes files and does nothing else.

## Procedure

1. **Inspect the target repo** (read-only): default branch, build tool and test command, existing
   `.github/workflows` (the PR CI workflow's `name:`, file and required check names), existing
   `.dmtools/`, `.github/agents|skills|instructions`, and whether a `.knab-agents` copy already exists.
2. **Ask only what cannot be read**: Jira project key, Jira status names, issue types, stack
   (`java` or `angular`), mode, who owns the Copilot token. Mode defaults to `vendored` (files are copied
   into the repo, no cross-repo access needed); use `referenced` only if the org allows calling this
   library's workflows and a pinned library SHA is available.
3. **Write `factory.values.json`** outside the target repo's tracked files (or in the scratch area) from the
   keys in [values and ownership](references/values-and-ownership.md). No secrets, ever.
4. **Preview**: `python <library>/scripts/install_pipeline.py <repo> --values factory.values.json --mode <mode> --stack <stack> --dry-run`
   (Windows: `scripts\install-pipeline.ps1`, macOS/Linux: `scripts/install-pipeline.sh`). Show the plan and any CONFLICT lines.
5. **Apply only on the user's explicit yes**: rerun without `--dry-run`. Exit code 2 means conflicts were left untouched; explain them, never force.
6. **Project-owned follow-up** (offer, then do on request): fill `.github/instructions/ci-gate.instructions.md`
   from the real CI workflow; adjust `CLI_ALLOWED_COMMANDS` and prompts in `.dmtools/runners/<stack>/`; for a
   new stack copy `runners/java` to `runners/<stack>`, then edit agent names, commands and prompt files.
7. **Handoff**: files written, decisions made, the printed variables/secrets checklist, and the rollout order
   (commit, SM dry run, enable switch, one throwaway ticket). State clearly that nothing was run or enabled.

## Boundaries

- Linux runners and bash only in generated CI files. No Windows/macOS runner variants.
- Do not push, set repository variables/secrets, dispatch workflows, set `JIRA_SM_ENABLED`, change branch
  protection, or run dmtools. Printed `gh` commands are for the user to run.
- Pins: `DMTOOLS_VERSION`, `COPILOT_CLI_VERSION`, `AGENTS_VERSION` and upstream/library SHAs must be concrete
  tested values; `latest` only if the user asks for it explicitly.
- Never overwrite project-owned files. The installer enforces this; do not bypass it by editing the manifest.
- The `angular` stack is a preview: the library has no generic headless Angular developer/reviewer yet. Say so,
  and ask whether the project supplies its own agents/skills before setting `preflight_skills`/`preflight_agents`.
- Related skills: `github-actions-sdlc-pipeline` (design and ownership), `dmtools-agent-authoring` (runner edits),
  `ai-sdlc-security-governance` (tokens and permissions).
