# Team guide: install and use the conversion kit

Local work uses **GitHub Copilot CLI or Desktop directly**. There is no pipeline, server or dashboard to run. Selecting
an agent never grants credentials, approval, merge or deployment authority.

## 1. Requirements

- GitHub Copilot CLI or Desktop with your authorized account (see your organization's setup). Check agents and skills
  appear in the picker (`/agent` in the CLI) after installing: client discovery is the one thing this kit cannot test
  for you (see section 7).
- Node.js 20 or newer (the helper scripts and the installer) and Python 3.9 or newer (record, replay and fuzz scripts).
- For real conversions: the project's own toolchain (Node and its package manager; JDK 21; no .NET SDK, .NET originals are never started;
  Docker or Podman for scratch services) **or** the container image of this kit, which brings JDK 21, Node, Chromium for
  Playwright, Gradle (to create wrappers) and Copilot CLI.

## 2. Install the agents and skills

The kit's agents (`conv-*.agent.md`) and its skills (`convert` and `java-spring-conversion`) are part of this library's catalog. From the library root,
use the library installers. They copy the whole catalog, not only the kit.

**User level (recommended, shared by all your projects)**

```bash
bash scripts/install-local-assets.sh user --dry-run
bash scripts/install-local-assets.sh user
```

```powershell
& scripts\install-local-assets.ps1 -Scope User -DryRun
& scripts\install-local-assets.ps1 -Scope User
```

Copies `.github/agents/*.agent.md` to `~/.copilot/agents/` and every complete skill folder to `~/.copilot/skills/`
(references, templates, assets and scripts included). It does not copy instructions.

**Repository level (one project)**

```bash
bash scripts/install-local-assets.sh repository /path/to/your/project
```

Copies the same into `<project>/.github/agents` and `.github/skills`. Your project's own
`.github/copilot-instructions.md` is never touched: add the lines of
[templates/consumer-copilot-instructions.snippet.md](../templates/consumer-copilot-instructions.snippet.md) yourself.
The two `conv-*.instructions.md` files are optional path-scoped reminders. The library installers do not copy
instructions except in headless mode. Copy those two into the project's `.github/instructions/` by hand if you want
them; the agents and skills do not depend on them.

**Behavior of the installer.** It checks the whole catalog first. Identical copies are skipped. A copy that this script
installed earlier and nobody edited is updated. Anything else that differs (an unmanaged copy, a local edit) is a
conflict and **nothing is copied**: back it up or remove it, then run again. Linked paths are refused. Bookkeeping is
in `.knab-agents-state` under the install root; do not edit or commit it. Pull the library and rerun to refresh; a
`git pull` alone does not update installed copies.

**Optional: protect the source.** Copy `conversion-kit/templates/hooks/conv-protect-source.json` and `.mjs` to
`.github/hooks/` of the application repository. Copilot then denies its edit tools inside the source of an unfinished
slice. Repository hooks run only in a trusted folder and need `node`. Shell commands are not covered; the source
fingerprint finds those changes at review and report.

**Earlier standalone install.** If you installed the kit before it joined this library (its own installer and
`.conv-kit-state`), remove `~/.copilot/agents/conv-*`, `~/.copilot/skills/conv-*` and `~/.copilot/.conv-kit-state`
first, otherwise the library installer reports the differing copies as conflicts.

**Upgrading from the version with only `convert`.** Run the installer again. It updates `convert` and adds
`java-spring-conversion`; without the second skill a Spring slice cannot close its `convert` and `final-verify` stages.

**Upgrading from the version with many `conv-*` skills.** The kit is now two skills, `convert` and
`java-spring-conversion`. The installer does not
delete skills that left the library, and Copilot would load the old ones next to the new one. Remove them once, from
the place you installed to (user level shown; for a repository use `.github/skills`), then run the installer:

```bash
ls -d ~/.copilot/skills/conv-*        # check the list first
rm -r ~/.copilot/skills/conv-*
```

The `conv-*` agents stay. Slices in progress keep their `.conversion/` folder. `conv-state.mjs validate` is stricter now
and may name evidence that an old slice never wrote. Backend slices from before the logic ledger need `source.mode` in
`run.json` and a `ledger.json`: reset them to `discovery`, or start them again.

Restart or reload the client after installing if the agents do not show up.

## 3. Convert a first slice

1. Open the application repository, start `copilot`, select the agent with `/agent` (`conv-lead`).
2. Give an ordinary task, one kind. Name the application to convert all of it, or name a part:

```text
Use conv-lead to start a conversion slice: the cart and checkout routes of apps/storefront (React) to Angular.
Run continuously until done or blocked. Do not commit or push.
```

```text
Use conv-lead to convert the whole application apps/shop-api (Node, Express) to Spring Boot.
Run continuously until done or blocked. Do not commit or push.
```

3. `conv-lead` runs intake, records conventional defaults in `.conversion/<slice>/`, and continues through the
   workflow automatically:

```text
Use conv-lead to continue slice storefront-cart.
```

4. The agent keeps running stages and required scripts until completion, a rework request, failed validation,
   unrepaired checks, missing credentials with no safe fallback, unsupported scope, unsafe target state, destructive
   action, or external side effect. Gate files under `.conversion/<slice>/gates/` are evidence checkpoints written as
   `recorded` or `auto-accepted`; they do not require approval to continue.
5. Check the state any time: `node ~/.copilot/skills/convert/scripts/conv-state.mjs next .conversion/<slice>`.
   To preview the remaining stage sequence without changing files, run
   `node ~/.copilot/skills/convert/scripts/conv-state.mjs sequence .conversion/<slice>`.
   What is transferred and what is not: `node ~/.copilot/skills/convert/scripts/logic-ledger.mjs summary .conversion/<slice>`.
   A big application has a folder with `app.json`; `next` works on it too and names the slice.

Prompts for single stages are still possible, but the default conversion behavior is continuous. Stage order is fixed;
`conv-state.mjs` still refuses invalid state, failed stages and unsafe blockers.

## 4. Container (Copilot CLI inside Docker or Podman)

```bash
bash conversion-kit/scripts/conv-container.sh build
bash conversion-kit/scripts/conv-container.sh up        # scratch Postgres; add --profile dotnet (MongoDB) or --profile mocks
export COPILOT_GITHUB_TOKEN=...                         # your own token, from your shell, never in a file
bash conversion-kit/scripts/conv-container.sh run --repo ~/work/acme-shop --env NPM_TOKEN
bash conversion-kit/scripts/conv-container.sh down
```

`run` mounts the original repository **read-only** at `/source`, creates a writable git clone `~/work/acme-shop-conv`
mounted at `/work`, mounts the library read-only at `/kit` and installs its agents for the container user at start
(`bash /kit/scripts/install-local-assets.sh user`). Scratch
services are reachable by name (`postgres:5432`, `mongo:27017`); use `TEST_JDBC_URL=jdbc:postgresql://postgres:5432/...`.
After the session, review the workspace (`git -C ~/work/acme-shop-conv status`) and bring the branch back with
`git fetch`. PowerShell: `conversion-kit\scripts\conv-container.ps1`. `CONV_ENGINE=podman` uses Podman.

One stage per call without the interactive UI: `... run --repo X -- copilot -p "Use conv-lead to continue slice S"`
(flags for non-interactive use and tool permissions differ by Copilot CLI version: read `copilot --help`, and grant only
what the slice needs).

## 5. What the kit never does

It does not commit, push, publish, deploy, change trackers, touch production systems, store credentials, or perform
destructive cleanup. Gate files are local evidence checkpoints, not release approvals. It does not write credentials to
files; secrets are environment variables by name. It does not weaken quality checks or edit the oracle outside the
oracle stage.

## 6. Troubleshooting

- *Agent not in the picker:* re-run the installer with `--dry-run`, check the destination folders, restart the client.
- *Conflict reported:* a differing copy exists that the script did not install; move it away and rerun.
- *"stage X is failed/blocked":* `conv-state.mjs validate` found a failed or unsafe state; fix the recorded reason or
  reset with `conv-state.mjs reset <dir> --to <stage>`.
- *Scaffold cannot reach `start.spring.io`:* ask for access, or download `starter.zip` where it is reachable and pass it to
  `scaffold-spring.mjs` with `--zip`. The project contains its own Gradle wrapper.
- *"has no target.backend.spring_boot_version":* the profile is from the Spring Boot 3 version of the kit. For a new
  conversion replace `spring_boot_major: 3` with `spring_boot_version: "4.2.0"`. A conversion that already has a Boot 3
  target is not migrated: finish it with the previous version of the kit.
- *.NET original:* it is never started. Supply a HAR file or a non-production URL for observed answers; otherwise they are
  derived from the code and the oracle is `warned` (`derived-contract`).
- *Oracle cannot run the original (Node, React):* the oracle stage stops with the reason; supply the missing registry token, database
  seed or HAR file and run the stage again.

## 7. What is verified and what is not

| Item | Status |
|---|---|
| Kit structure, Copilot format limits, names, links, size budgets | checked by `python3 scripts/check_library.py` from the library root |
| Helper scripts (state, order, contract diff, coverage, report numbers, verify) | `python3 scripts/check_library.py` and `python3 -m unittest discover -s .github/skills/convert/scripts -p "test_*.py"` from the library root. The library installer is `scripts/install-local-assets.sh`, not a kit script |
| Agent and skill discovery paths (`~/.copilot/...`, `.github/...`) | **unverified here**: copied from the Knab library guide; confirm in your client |
| Delegation from `conv-lead` to role agents | **unverified**: agent text says to read the role agent file and act as it when the client cannot delegate |
| `.github/instructions/*.instructions.md` `applyTo`, `AGENTS.md` loading in the CLI | **unverified** |
| Slash commands (`/agent`, `/model`, `/add-dir`) and `copilot -p` flags | **unverified**: check the installed version |
| Source protection hook | script tested; **unverified in a client**: the GitHub reference does not document the argument names of edit tools, so the script accepts any path-like argument. Try one denied edit before you rely on it |
| Token variable names for the container (`COPILOT_GITHUB_TOKEN`, `GH_TOKEN`, `GITHUB_TOKEN`) | **unverified**: check the CLI documentation |
| `npm install -g @github/copilot` in the Dockerfile | **unverified**: check the package name for your CLI version |
| Spring scaffold with real versions | run on 2026-12-23: Spring Boot 4.2.0, JDK 21.0.7, `./gradlew clean check` with PostgreSQL in Docker |
| Spring scaffold in GitHub Actions | **not run** |
| Container image build, compose file | **not run** |
| End-to-end conversion of any kind | **not run**: see [PILOT.md](PILOT.md) |
