# Governance checklist

Adapted from the user-provided skill; upstream settings must be verified for
the pinned provider/pack and project policy.

| Boundary | Required control/evidence |
|---|---|
| Credentials | Repository/task-scoped identities, short-lived credentials where supported, explicit secret mapping; separate author/reviewer/publisher privileges |
| Actions | Minimum workflow/job permission ceiling; no secret-bearing `pull_request_target` execution of untrusted PR-head code |
| Jenkins | Trusted pipeline definition, isolated workers, protected credential binding, approved revision and parameter validation |
| Provider | Least-privilege tools/environment/egress; reviewer cannot shell or write unauthorized paths, but required native skill reads/invocation remain available |
| Output publication | Deterministic schema/path/target validation before external writes; no arbitrary commands or URLs from model output |
| Review/merge | Independent reviewer process, current HEAD/base checks, protected review/merge rights; agent labels alone do not override policy |
| Supply chain | Immutable actions/workflows/packs/runtime/payload pins and verified asset checksums; ownership-safe native updates |
| Data | Approved provider/classification, sanitized logs/evidence, no tokens or customer secrets in commits/prompts/artifacts |
| Liveness | Project-measured timeouts/retry/rework limits, locks and idempotency, structured needs-input/resume |
| Recovery | Tested scoped pause/kill switch, audit, accountable re-enable procedure; no destructive blanket cleanup |

The reference uses Copilot restricted permission settings, tool allow/deny lists
and environment filtering; exact flag names/capabilities depend on the wrapper.
Do not assume fa sandbox/redaction behavior exists in native Copilot or select
blanket allow-all as a compatibility workaround.

Protect source-managed governance files with the project's review ownership.
An authorized configuration task may edit its requested files, but cannot bypass
review. Secret scanners, dependency checks, coverage and CRAP thresholds are
project-owned; do not import reference constants.

Reference stop mechanisms such as `blocked`, `agent:skip` or merge-enable variables
are not universal controls. Verify the actual scheduler and publisher honor the
selected switch. Describe containment and resumption evidence before recommending
a live intervention. Do not weaken human approval requirements to accommodate AI.
