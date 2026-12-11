---
name: appian-interface-converter
description: Convert a custom Appian interface (rule or expression rule such as CSA_SalesPipelineDashboard; given as SAIL, name, UUID or site URL) to Angular + vanilla JS under examples/ of the Appian Style library, reusing library components and creating missing palette components first. Not for built-in a!X components; use appian-component-creator.
---

# Appian interface converter

Invoke the `appian-style-library` skill, then follow its
`references/interface-converter.md` procedure for the one interface requested.
When a palette component is missing from the library, follow
`references/component-creator.md` (or hand off to `appian-component-creator`)
before continuing.

Locate the Style library (`knab-appian-style-library`) with the skill's "Locating
the Style library" rules; if it cannot be found, stop and ask. Input may be pasted
SAIL or raw `.sail` files in the project (read-only); Appian MCP is optional. Output
goes to the library's `examples/{slug}/` only, never into `interface_components/`.
Never edit the shared agents library.

Nested `rule!X()` interfaces are converted as their own examples, not inlined.
Mock record data and say in the report that live queries need a backend. If SAIL
cannot be fetched (no Appian MCP, no access), ask the user to paste it; do not guess.
Finish with the output report the procedure defines, including anything that could
not be verified (for example tests you could not run).

Agent selection grants no permission to publish, push, deploy or change Appian
objects. Never put credentials or environment secrets in files or reports.
