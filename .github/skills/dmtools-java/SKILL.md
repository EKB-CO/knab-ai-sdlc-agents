---
name: dmtools-java
description: Design and assess an explicitly requested switch to Java DMTools from epam/dm.ai, including headless bootstrap, Gradle source builds, configuration and Jira/Confluence/GitHub/Copilot integration compatibility on GitHub Actions/Jenkins. Use for Java-specific factory work or Dart-to-Java comparison, not automatic fallback or local dmtools execution.
---

# Java DMTools factory alternative

Java runtime: [epam/dm.ai](https://github.com/epam/dm.ai). Dart remains the default.
The personal `dmtools-cli-setup` skill now describes Dart; this separate skill
preserves the Java alternative using verified DM.AI documentation, not a misleading
copy of that Dart procedure.

## Procedure

1. Confirm an explicit Java runtime request or comparison. Record the reason,
   approved version, headless CI owner and scope. Never switch on a Dart failure
   without approval.
2. Read the pinned DM.AI README, installation/configuration docs and relevant
   implementation. Use [Java setup](references/runtime-setup.md) only when needed.
3. Compare runtime dependencies, CLI/runner/pack behavior, configuration precedence,
   required integration tools and native Copilot invocation. Parity claims require
   evidence; do not assume every config or provider behavior is identical.
4. Draft approved worker bootstrap/configuration changes. Java runtime needs the
   release's supported JVM; Java source builds use the committed Gradle Wrapper.
   Do not install/run dmtools on teammates' machines.
5. Plan isolated headless validation with pinned artifacts, output contracts,
   least privilege, exact revisions and rollback. Keep the native shared payload
   separate from runtime installation. No skill bodies in `cliPrompts`.
6. Save the proposed switch/compatibility matrix, decisions, configuration changes
   and required CI evidence. Do not claim a switch was exercised until authorized
   worker checks have run and results are available.

Jira/Confluence/GitHub credentials remain scoped CI secrets. GitHub Actions and
Jenkins stage ownership must be explicit; no duplicated lifecycle or merge loop.
The local factory specialist is not a headless agent, regardless of runtime.

## Expected output

A proposed Java setup or runtime-switch artifact with compatibility findings,
pinning, migration/rollback steps, approval boundaries and headless tests. Unknown
capabilities and missing required dependencies are explicit blockers.
