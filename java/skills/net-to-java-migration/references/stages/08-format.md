# Stage 08: Format (software-developer; devops-engineer for IaC/CI files)

Output: `08-format/format-report.md` (project scope) or one execution-log line (task scope).

1. Use the approved formatter (default Spotless + google-java-format).
2. `./gradlew spotlessCheck`; if clean, record it and stop.
3. Else `./gradlew spotlessApply`, confirm via `git diff --stat` that only formatting changed (IaC: the tool's format command, e.g. `terraform fmt -recursive`).
4. Re-run `spotlessCheck` and `./gradlew build` to prove no semantic change. Failures mean a real problem: fix at the cause.
5. Never hand-format or disable the formatter for files; fix the configuration once and note it. Do not mix formatting with behaviour changes in one commit.
6. Report tool/version, files changed and observed results; never claim runs that did not happen.
