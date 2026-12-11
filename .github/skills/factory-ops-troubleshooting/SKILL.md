---
name: factory-ops-troubleshooting
description: Diagnose stalled factory stages, stale locks, provider/startup failures, review loops or missing CI/merge evidence across Jira/Confluence, GitHub and Actions/Jenkins. Use for sanitized run analysis and recovery planning; dmtools reproduction stays on authorized headless workers.
---

# Factory operations and troubleshooting

1. Collect sanitized tracker state, PR HEAD/base/checks/reviews and relevant CI
   run/stage evidence. Include runtime/pack/payload versions and timestamps.
2. Read [triage and recovery](references/triage.md) for stuck-loop analysis.
   Cross-check tracker, SCM and actual CI owner; one source alone is insufficient.
3. Identify observed signal, failing layer and evidence-supported cause.
   Distinguish unavailable telemetry from zero usage or successful invocation.
4. Propose the least destructive scoped repair and authorized headless reproduction.
   Never run dmtools locally, remove locks blindly or dispatch jobs implicitly.
5. Save a recovery/verification handoff with active-run checks, approval,
   artifact/version/resume identity and escalation if evidence remains missing.

Output: diagnosis with evidence/confidence, scoped fix, recovery prerequisites
and checks to prove the current revision/stage is healthy.
