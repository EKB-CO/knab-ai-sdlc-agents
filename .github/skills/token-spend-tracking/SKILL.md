---
name: token-spend-tracking
description: Analyze sanitized factory token usage and design spend rollups, pricing coverage and project-specific budgets across Actions/Jenkins. Use for cost dashboards, budget/history proposals or consumption trends; unknown usage/prices remain explicit and reports do not stop jobs.
---

# Spend tracking

1. Identify actual provider metrics, semantics, data coverage, run/segment
   identities and verified pricing/accounting. Subscription billing is not
   inferred from generic API token rates.
2. Read [accounting reference](references/accounting.md) for analysis/report
   design. The source prototype was fa-ledger-specific; validate adapters before
   treating native Copilot metrics as that schema.
3. For normalized sanitized offline data, use the bundled
   [report script](scripts/spend_report.py) only after confirming its input
   contract. It has no network access, no publication and no dmtools dependency.
4. Compare matched periods/tasks with coverage and unpriced rows disclosed.
   Select budgets from evidence; do not import the source's default alert caps.
5. Save a report/history/publishing proposal with headless ownership and approvals.
   Reports do not enforce containment or mutate tracker/SCM state.

Output: totals and breakdowns with telemetry/pricing coverage, estimated token
cost clearly labeled, budget/trend proposal and validation gaps.

Offline example (Python required for this optional script, not agent onboarding):

```text
py -3 -I .github\skills\token-spend-tracking\scripts\spend_report.py --ledger <sanitized-ledger.json> --pricing <verified-pricing.json>
```

Replace placeholders with approved local artifact paths. No prices or provider
credentials are bundled. History/output writes must be explicitly selected;
never execute dmtools locally to fetch data.
