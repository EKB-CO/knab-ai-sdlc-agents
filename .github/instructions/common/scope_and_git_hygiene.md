# Scope & Git hygiene (applies to every dev / rework leg, any stack)

A pull request contains **only** the change the ticket (or review thread) asks for.

## Scope
- Implement exactly the requested fix/story. No drive-by refactors, formatting sweeps, dependency bumps, CI/workflow edits or "while I was here" cleanups.
- If you find an unrelated problem, mention it in `outputs/response.md` as a follow-up. Do not fix it in this branch.
- A change outside the ticket's area (other module, build config, CI) is allowed only when the fix cannot work without it — justify it in the PR body.

## Never stage or commit (even if they exist in the working tree)
- Agent / tooling state: `.fah/`, `.dmtools/`, `.dmtools-target-workingdir`, `.dmtools-logs/`, `input/`, `outputs/`, `.claude/`, `*.log`
- Build output & caches: `target/`, `build/`, `dist/`, `node_modules/`, `.angular/`, `.mvn/wrapper/dists/`, `.gradle/`
- Secrets and env files: `.env*`, credentials, tokens, keystores
- CI / repo-wide config (`.github/workflows/**`, `.gitignore`, wrapper scripts) unless the ticket is explicitly about them

## How to stage
1. Never run `git add -A`, `git add .` or `git commit -a`. Stage explicit paths only: `git add <file> [<file>...]`.
2. Before the final commit run `git status --short` and `git diff --cached --stat`. Every listed file must be justifiable from the ticket. Unstage the rest with `git restore --staged <path>`.
3. Before declaring completion run `git diff --stat origin/<base>...HEAD`. If a file there is unrelated, remove it from the branch (restore it from the base branch) and re-commit.
4. If the working tree already contained uncommitted changes you did not make, leave them alone: do not stage, reset or delete them.

## Completion check (write into `outputs/response.md`)
List the files changed in the branch and, in one line each, why they belong to the ticket.
