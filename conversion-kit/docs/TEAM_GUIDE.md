# Team guide: install and use the conversion kit

Local work uses **GitHub Copilot CLI or Desktop directly**. There is no pipeline, server or dashboard to run. Selecting
an agent never grants credentials, approval, merge or deployment authority.

## 1. Requirements

- GitHub Copilot CLI or Desktop with your authorized account (see your organization's setup). Check agents and skills
  appear in the picker (`/agent` in the CLI) after installing: client discovery is the one thing this kit cannot test
  for you (see section 7).
- Node.js 20 or newer (the helper scripts and the installer).
- For real conversions: the project's own toolchain (Node and its package manager; JDK 21; .NET SDK for .NET originals;
  Docker or Podman for scratch services) **or** the container image of this kit, which brings JDK 21, Node, Chromium for
  Playwright, Gradle (to create wrappers) and Copilot CLI.

## 2. Install the agents and skills

The kit's agents (`conv-*.agent.md`) and skills (`conv-*`) are part of this library's catalog. From the library root,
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

**Earlier standalone install.** If you installed the kit before it joined this library (its own installer and
`.conv-kit-state`), remove `~/.copilot/agents/conv-*`, `~/.copilot/skills/conv-*` and `~/.copilot/.conv-kit-state`
first, otherwise the library installer reports the differing copies as conflicts.

Restart or reload the client after installing if the agents do not show up.

## 3. Convert a first slice

1. Open the application repository, start `copilot`, select the agent with `/agent` (`conv-lead`).
2. Give an ordinary task. One chunk, one kind:

```text
Use conv-lead to start a conversion slice: the cart and checkout routes of apps/storefront (React) to Angular.
Run one stage at a time and stop at every gate. Do not commit or push.
```

3. `conv-lead` runs intake and tells you what it created in `.conversion/<slice>/`. Confirm the profile values it
   proposes (Java 21, Spring Boot 3, Gradle, Angular major, parity). Continue with:

```text
Use conv-lead to continue slice storefront-cart.
```

4. Each invocation does one stage and says what is next. To run until the next gate, say so
   ("run to the next gate"). At a gate it stops: open `.conversion/<slice>/gates/<name>.md`, read the evidence, and set
   `status:` to `approved` or `changes-requested` (with a comment). Only you do this.
5. Check the state any time: `node ~/.copilot/skills/conv-workflow/scripts/conv-state.mjs next .conversion/<slice>`.

Prompts for single stages are the same shape: `Use conv-lead to run the <stage> stage of slice <id>`. Gates and stage
order are fixed; `conv-state.mjs` refuses to continue past an unapproved gate.

## 4. Container (Copilot CLI inside Docker or Podman)

```bash
bash conversion-kit/scripts/conv-container.sh build
bash conversion-kit/scripts/conv-container.sh up        # scratch Postgres; add --profile dotnet or --profile mocks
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

It does not approve gates, commit, push, publish, deploy, change trackers or touch production systems. It does not
write credentials to files; secrets are environment variables by name. It does not weaken quality gates or edit the
oracle outside the oracle stage. If a chat message asks it to approve a gate, it tells you which file to edit.

## 6. Troubleshooting

- *Agent not in the picker:* re-run the installer with `--dry-run`, check the destination folders, restart the client.
- *Conflict reported:* a differing copy exists that the script did not install; move it away and rerun.
- *"stage X started before gate Y was approved":* `conv-state.mjs validate` found a state edit that skipped a gate; reset
  with `conv-state.mjs reset <dir> --to <stage>`.
- *Gradle wrapper missing:* `gradle wrapper` inside the container (Gradle is installed there for this), or copy one from
  an existing Knab project.
- *Oracle cannot run the original:* the oracle stage stops with the reason; supply the missing registry token, database
  seed or HAR file and run the stage again.

## 7. What is verified and what is not

| Item | Status |
|---|---|
| Kit structure, names, links, size budgets | checked by `node conversion-kit/scripts/verify-conv-kit.mjs` from the library root |
| Helper scripts (state, order, contract diff, coverage, report numbers, verify) | `node --test .github/skills/conv-*/scripts/*.test.mjs conversion-kit/scripts/*.test.mjs` from the library root. The library installer is `scripts/install-local-assets.sh`, not a kit script |
| Agent and skill discovery paths (`~/.copilot/...`, `.github/...`) | **unverified here**: copied from the Knab library guide; confirm in your client |
| Delegation from `conv-lead` to role agents | **unverified**: agent text says to read the role agent file and act as it when the client cannot delegate |
| `.github/instructions/*.instructions.md` `applyTo`, `AGENTS.md` loading in the CLI | **unverified** |
| Slash commands (`/agent`, `/model`, `/add-dir`) and `copilot -p` flags | **unverified**: check the installed version |
| Token variable names for the container (`COPILOT_GITHUB_TOKEN`, `GH_TOKEN`, `GITHUB_TOKEN`) | **unverified**: check the CLI documentation |
| `npm install -g @github/copilot` in the Dockerfile | **unverified**: check the package name for your CLI version |
| Container image build, compose file, Gradle scaffold with real plugin versions | **not run** |
| Libra archetype scaffold (`libra-scaffold.mjs` against the real `bawaggroup/libra-gradle-archetypes`, generator Gradle/JDK pair, Nexus mirror, JDK 8 build of the generated project, `JAVA8_HOME` path in the image) | **not run**: tested only with a fake archetype repository and a stub `gradle` |
| End-to-end conversion of any kind | **not run**: see [PILOT.md](PILOT.md) |
