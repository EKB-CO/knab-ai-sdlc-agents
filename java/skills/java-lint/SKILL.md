---
name: java-lint
description: Runs Spotless, Checkstyle and Error Prone on the changed Java files of a Gradle project, even one with no linters configured. Use when the user asks to lint or format Java code, or wants Java changes checked before a commit, merge request or review. Not for Maven.
---

# Java lint

`python3 <this skill>/scripts/lint.py [fix] [--base REF] [--all] [--project DIR] [--spotless-limit N]`

Takes the files changed since the main branch, untracked ones included. Pass `--base` when the branch was cut from
another branch, `--all` for every file. The output lists at most 10 files for Spotless; `--spotless-limit` changes that,
`0` lists all. Checkstyle and Error Prone findings are always complete.

Linter versions come from the project. A linter the project does not have gets the skill's version, and so does a
Checkstyle or Error Prone version that fails to run. The `TOOLS` line shows what ran. The Spotless format is the
project's own if it has one. Checkstyle and Error Prone rules are always the skill's, so the project's own
`checkstyleMain` can still report other things.

## Check (default)

Run without `fix`, report, edit nothing. If there are findings, offer `/java-lint fix`.

## Fix

Only when the user typed `/java-lint fix` or asked to fix or format the code.

1. Run with `fix`. It applies Spotless to whole files, so an old file can get a large diff; tell the user when that
   happens. Checkstyle and Error Prone findings are yours to fix.
2. Fix the findings in the code and rerun, at most two times. What remains goes to the user.
3. Ask the user when the right fix is unclear: what an empty `catch` should do, or whether a public API or JSON field
   can be renamed.
4. Fix the code, do not hide the finding: no `@SuppressWarnings`, no edits to `checkstyle.xml`, no smaller file scope
   unless the user agrees.
5. Run the tests that cover the edited files. If there are none, run the module's tests and say the change is not covered.

## Report

- `CLEAN` or `FINDINGS: n`: give the tool versions, the scope and number of files with every limit from that line (such
  as "only for format"), then all findings, likely bugs first. Keep the script's form for all three linters, one block
  per rule with its places under it:

  ```
  [ReferenceEquality] strings are compared with == (3)
    src/main/java/com/example/A.java:5, 9
    src/main/java/com/example/B.java:5
  [Spotless] not formatted (files: 1)
    src/main/java/com/example/C.java:2-7, 12
  ```

  If the Spotless block says `... and n more files`, repeat that.
- `NOT CHECKED: reason` (exit code 2; findings give 1): there is no result. Give the reason and never call the code clean.
- After `fix`, also say what was reformatted, what was fixed, which fixes change behaviour or remove code, and what is
  left, each with its `path:line`.
