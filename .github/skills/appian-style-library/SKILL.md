---
name: appian-style-library
description: Convert Appian SAIL to Angular using the Appian Style library - create an Angular + vanilla JS analog of a built-in SAIL component (a!dropdownField, a!cardLayout) or convert a custom Appian interface (rule!X, UUID, name, site URL) into an example. Use for Appian-to-Angular migration work inside a project that contains the Style library.
---

# Appian Style library: SAIL to Angular

Two procedures, chosen by what is being converted. They are separate on purpose:

| Input | Output location | Procedure |
|---|---|---|
| Built-in SAIL component from the [Appian palette](https://docs.appian.com/suite/help/26.10/SAIL_Components.html) (`a!dropdownField`, `a!cardLayout`, ...) | `interface_components/` | [component-creator](references/component-creator.md) |
| Custom Appian interface (`rule!X`, interface name, UUID, site URL, or pasted SAIL) | `examples/{slug}/` | [interface-converter](references/interface-converter.md) |

Load only the reference for the task at hand. The interface converter calls the
component creator when it meets a palette component the library does not have yet.

## Locating the Style library

The library lives in its own repository (`knab-appian-style-library`), not in this
catalog. A valid library root contains `library-manifest.json`,
`interface_components/`, `examples/` and `scripts/create-component.mjs`. Resolve
the root in this order and use the first match; tell the user which one you used:

1. The current directory, if it is a library root.
2. The path in the project's `appian-style-library.path` setting (a line
   `appian-style-library.path: <path>` in the project's `AGENTS.md`,
   `.github/copilot-instructions.md` or `README.md`), or one the user names.
3. Conventional locations: `./.appian-style-library/` (clone or submodule) and the
   sibling `../knab-appian-style-library/`.
4. Otherwise stop and ask. Do not guess, create a library or write into this
   shared agents catalog.

Copilot can only read and write inside its allowed directories. If the library is
outside the working directory, ask the user to add it (`/add-dir <path>` in the
CLI, or open it as a workspace folder in Desktop). Relative paths in the
procedures are relative to the library root. Source input (raw `.sail` files)
stays in the project and is only read. Output goes to the library, which the user
reviews and commits there.

## Prerequisites (check before starting)

- The library root is resolved as above, with a Node/Angular toolchain for tests.
- Raw Appian source files (`.sail` interface/expression-rule exports) are
  supported as input to the interface converter with no MCP at all. Record types,
  referenced rules and other objects that are not in the files stay unresolved:
  list them as open items instead of guessing.
- Appian MCP server (`appian`) for fetching interfaces/record types and for the
  CSS-measurement test interface, and a browser MCP (`rea`,
  `capture_browser_scenario`) for measuring live CSS. Both are optional in the
  sense that without them you cannot measure or fetch: ask the user to paste SAIL
  and CSS measurements instead, or follow each procedure's documented fallback.
  Never invent property lists or pixel values.
- Appian credentials and environment URLs belong to the user's MCP configuration.
  Do not write them into files, specs or output reports.

## Rules that apply to both

- Read `library-manifest.json` first; reuse existing components before creating
  anything. Properties come from the Appian 26.10 documentation, not memory.
- Keep writes inside the library's own folders (`interface_components/`,
  `examples/`, `scripts/specs/`, `library-manifest.json`, `README.md`).
  Do not delete the persistent Appian test interface or change Appian objects
  other than that test interface.
- Verify with the manifest JSON check and `ng test` as each procedure states; if
  tests cannot run, report the exact command for the user instead of claiming success.
- Selecting this skill grants no authority to publish, push, deploy or alter
  tracker state.
