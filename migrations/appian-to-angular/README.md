# Appian to Angular

Two native agents convert Appian SAIL into Angular using the team's Appian Style
library (HTML/CSS/JS analogs of Appian components with Angular 18+ standalone
bindings). Both load the self-contained
[`appian-style-library`](../../.github/skills/appian-style-library/SKILL.md) skill.

| Task | Agent | Output |
|---|---|---|
| Built-in SAIL component (`a!dropdownField`, `a!cardLayout`) has no library analog yet | `appian-component-creator` | `interface_components/` |
| Convert a custom interface (`rule!X`, name, UUID, URL or pasted SAIL) | `appian-interface-converter` | `examples/{slug}/` |

## Prerequisites

- The **Style library** is its own repository, `knab-appian-style-library`; it is
  not part of this catalog. The agents find it in this order: current directory,
  an `appian-style-library.path: <path>` line in the project's `AGENTS.md` /
  `.github/copilot-instructions.md`, then `./.appian-style-library/` or the sibling
  `../knab-appian-style-library/`. Otherwise they ask.
- If the library is outside your working directory, grant access (`/add-dir <path>`
  in Copilot CLI, or add it as a workspace folder in Desktop).
- Raw Appian source files (`.sail`) in your project are enough as input; the agents
  read them and never modify them. Output (components, examples) is written to the
  library checkout for you to review and commit there.
- Node 18+/npm and the Angular toolchain for `ng test`.
- Optional: Appian MCP server (`appian`) and a browser MCP (`rea`) for fetching
  interfaces and measuring live CSS. Without them, paste SAIL and measurements
  manually. Credentials stay in your MCP configuration, never in files.

## Example

```text
Use appian-interface-converter to convert the Appian interface ESC_CSALeadSummary.
Create any missing palette components first. Do not push or publish anything.
```

Install the agents and skill with the [copy scripts](../../docs/TEAM_GUIDE.md)
(they are copied with the rest of the catalog).

## Headless mode

These assets are interactive only. They are listed in `.github/headless-excluded.txt`, so the
headless installer never copies them into a CI run.
