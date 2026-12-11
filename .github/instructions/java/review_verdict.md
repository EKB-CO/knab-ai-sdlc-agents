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
