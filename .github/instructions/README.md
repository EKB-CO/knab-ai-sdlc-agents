# Shared native instructions and supporting guides

`common.instructions.md`, `java.instructions.md` and
`native-assets.instructions.md` are short native path-scoped instructions.
Preserve consumer-owned instructions and resolve conflicts before integration.

`common\scope_and_git_hygiene.md` and `java\*.md` retain the longer legacy guides
as demand-loaded supporting documents. Plain `.md` files are not themselves
path-scoped native instructions; do not rename every checklist to
`.instructions.md` or embed them all in `cliPrompts`.

`java-best-practices` links to `java\best_practices.md`; copy that dependency when
installing the skill elsewhere. Architecture/cloud/gate and headless review
conventions in the supporting files apply only when selected by the project.
Java source builds use Gradle.
