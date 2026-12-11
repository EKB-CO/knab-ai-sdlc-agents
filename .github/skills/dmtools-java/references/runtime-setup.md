# Java DMTools setup reference

Based on `epam/dm.ai` README and installation/configuration docs inspected on
2026-12-11. Verify exact behavior against the approved release's implementation;
documentation may disagree on configuration precedence.

## Worker bootstrap

- Select an approved immutable `epam/dm.ai` release, installer and checksums.
  The inspected README documents Java 17+; confirm the selected release's JVM
  requirements. No Dart/QuickJS dependency is assumed for this Java runtime.
- Inspect and verify installer/assets before CI execution. Do not pipe floating
  release URLs into a shell. Preserve existing configuration and curated native
  skills; the documented installer can install global skills. Verify the pinned
  `--no-skills` behavior rather than overwriting the shared payload.
- Record the resolved executable/version. Java and Dart use the command name
  `dmtools`; avoid ambiguous co-installation/PATH-based runtime selection.
- For a chosen source build, DM.AI documents the committed Gradle Wrapper and
  `:dmtools-core:shadowJar`. Confirm the pinned build/gate commands; do not add Maven.

## Integration/configuration review

Use the pinned `dmtools-ai-docs/references/configuration/integrations` guides
and the actual configuration reader as evidence. The overview describes an
environment-first order, while previous implementation evidence described
overrides/files before environment; resolve this for the chosen version instead
of copying either order unverified.

The inspected README includes Jira `JIRA_BASE_PATH`, `JIRA_EMAIL`,
`JIRA_API_TOKEN`, Confluence `CONFLUENCE_BASE_PATH`, `CONFLUENCE_EMAIL`,
`CONFLUENCE_API_TOKEN`, and GitHub `SOURCE_GITHUB_TOKEN`. Auth forms/aliases may
differ by release. Confirm required keys and scopes; never put secret values
in repository examples, artifacts or logs.

Separate dmtools integration authentication from the headless Copilot provider's
authentication/model selection. Verify provider-wrapper flags and restricted
permissions instead of adopting broad allow-all examples.

## Headless validation and rollback

The inspected README documents `dmtools --version` and `dmtools list`.
Validate help/job/tool schemas against the pinned version before generating
additional commands. Catalog presence is not connectivity, native invocation
or a safe end-to-end factory run.

Exercise selected runners, outputs, tracker/wiki/SCM behavior and native skill
loading in an isolated authorized CI run. Protect production targets and record
exact input/code/payload revisions. Never assume a dry-run flag makes publication
safe. Rollback restores approved runtime/configuration identities without
deleting unowned files or altering project requirements.
