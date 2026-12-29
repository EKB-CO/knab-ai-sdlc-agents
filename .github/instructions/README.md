# Shared native instructions and supporting guides

In the library, the Java and testing files are in `java/instructions/`; headless mode installs them here.

`common.instructions.md`, `java.instructions.md`, `testing.instructions.md`, `iac.instructions.md` and
`native-assets.instructions.md` are short native path-scoped instructions.
Preserve consumer-owned instructions and resolve conflicts before integration.

`common\scope_and_git_hygiene.md` and `java\*.md` retain the longer legacy guides
as demand-loaded supporting documents. Plain `.md` files are not themselves
path-scoped native instructions; do not rename every checklist to
`.instructions.md` or embed them all in `cliPrompts`.

`java-best-practices` is self-contained: its full rules live in
`references\best-practices.md` inside the skill. `java\best_practices.md` is only
a compatibility link; personal installations need no instructions directory.
Architecture/cloud/gate and headless review
conventions in the supporting files apply only when selected by the project.
Java source builds use Gradle.
