# knab-ai-sdlc-agents

Shared, project-agnostic instructions and skills for the AI SDLC agents (dmtools `fa-*` runners) used in KNAB repositories.
Project-specific config (Jira statuses, SM rules, runners, CI gate) stays in each consumer repo under `.dmtools/`.

## Layout

```
instructions/
  common/   stack-agnostic rules (scope & git hygiene)
  java/     Java rules: best_practices, architecture-design, review_role, review_checklist, review_verdict
skills/
  java/<skill>/SKILL.md   progressive-loading skills (java-best-practices)
```

Add a stack by creating `instructions/<stack>/` and `skills/<stack>/`. Keep content free of product names, real ticket keys and internal URLs.

## How consumers reference it

The repo is checked out next to the code as `.knab-agents/` (git-ignored, so agents never stage it) and runner `cliPrompts`
use plain relative paths, in the same way `./.dmtools/...` files are referenced:

```json
"cliPrompts": [
  "./.knab-agents/instructions/common/scope_and_git_hygiene.md",
  "./.knab-agents/skills/java/java-best-practices/SKILL.md",
  "./.dmtools/instructions/java/ci_gate.md"
]
```

dmtools `pack:` references only resolve against a released dmtools agent pack, so this repo is not a `pack:` source.
Use `"merge": ["params.cliPrompts"]` so these are appended to the parent pack's prompts.

CI (`jira-teammate.yml`) fetches it with the repo variable `KNAB_AGENTS_VERSION` (`latest` by default = latest release tag, or `main` when there are no releases); `KNAB_AGENTS_REF` pins any tag/branch/SHA and wins.

Locally:

```bash
git clone https://github.com/Ilyankova-CO/knab-ai-sdlc-agents .knab-agents   # in the consumer repo root
git -C .knab-agents checkout <tag-or-ref>                                    # optional pin
```
