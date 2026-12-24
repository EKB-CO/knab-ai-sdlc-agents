# Verdict and status rules for the Java lead reviewer

The verdict is the `recommendation` field of `outputs/pr_review.json` (machine-parsed; see the pack `instructions/pr_review/review_verdict_rules.md`). It drives what happens on GitHub and Jira.

| Findings | `recommendation` | Result on GitHub | Result on Jira ticket |
|---|---|---|---|
| No findings, or only 💡 / 🪶 | `APPROVE` | Formal **Approve** review submitted by the review agent; any earlier "Request changes" review by the agent is dismissed. Remaining suggestions are posted as non-blocking threads. | Ticket stays in / moves to review-passed flow; `pr_approved` label applied. |
| Any 🚨 BLOCKING | `REQUEST_CHANGES` (`BLOCK` for security / data loss) | Formal **Request changes** review with inline threads. | Status set to the "In Rework" status; developer is expected to address the notes. |
| Any ⚠️ IMPORTANT (no 🚨) | `REQUEST_CHANGES` | Same as above. | Same as above. |

## Rules

1. **Approve only when the PR genuinely meets the ticket** and CI is green. "No issues" means every ticket requirement is traced to code and tests — say so in `pr_review_general.md` (one line per requirement is enough).
2. **Never approve with an open BLOCKING/IMPORTANT finding**, and never `REQUEST_CHANGES` for suggestion/nit-level findings only.
3. Keep `issueCounts` consistent with the inline comments — the machine recomputes the verdict from them.
4. On a re-review (when `pr_findings.md` / previous threads exist): verify each earlier finding against the new diff, list fixed threads in `resolvedThreadIds`, and do not re-raise addressed items. A fixed PR must converge to `APPROVE`.
5. The general comment has three sections: **Summary**, **Key Issues**, **Next Steps** (what the developer must do to get approval). Under 20 lines.
6. If the ticket is missing or has no usable requirements, do not guess: raise one ⚠️ IMPORTANT finding asking for clarification and request changes.

## Working efficiently (headless review leg)

Every tool call re-reads the whole conversation so far, so orient once and read only what the verdict needs.

- **Layout is fixed; do not search for it.** Context is in `input/<TICKET>/`: `pr_info.md`, `pr_diff.txt`, `pr_discussions.md`, `review_policy.md`, `ticket.md`, `request.md`, `comments.md`. Write to `outputs/`. `input/` and `outputs/` are git-ignored, so glob searches over them can come back empty; list the directory instead.
- **The checked-out branch is the PR head.** The PR diff is `git diff origin/main...HEAD`. Do not use `HEAD^ HEAD`: the top commit can be pipeline bookkeeping (`.knab-pipeline-manifest.json`, `.dmtools/js/*`), not the change under review.
- **`pr_diff.txt` may be truncated** (its first lines say so). Then read the changed files named in `pr_info.md` rather than guessing at the cut-out middle.
- **Do not re-read what is already in your prompt**: this file, the verdict rules and the headless contract are inlined. Do not open them again, and do not read `pr_discussions_raw.json` when `pr_discussions.md` exists.
- **`comments.md` is Jira history**, mostly machine posts ("Review Started", review tables, usage JSON). Skim it for ticket requirements and human replies only; do not read it line by line.
- **Read a source file in full only when the diff hunk is not enough** to judge the change. Prefer a line range around the hunk.
- **Do not read back files you just wrote.** Write `outputs/pr_review.json` and `outputs/pr_review_general.md` once, correctly.
- Re-review: first check each earlier thread against the diff; spend the rest of the effort on new risk, not on re-deriving the whole PR.
