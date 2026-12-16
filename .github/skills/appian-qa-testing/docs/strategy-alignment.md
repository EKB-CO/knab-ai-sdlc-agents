# Alignment to the draft Appian migration test strategy (v0.4)

| Strategy | QA implementation |
|---|---|
| §§2–4, 6, 8 | S8 stories plus inventory/KIs, business-level shared BDD steps, lowest supported level, UI-first Appian and Angular/REST adapters. Dev unit/CRAP and RED testing stay in the migration workflow. |
| §5, §§11–12 | Independent design and human sample at QG1. Stabilize on Appian, then compare against a QA-selected reference. BA owns reconciliation and SME decisions. The approved reference run pins the diagram's "frozen" suite; acceptance and QG2–QG4 sign-off are external. |
| §§7, 9–10 | Evidence-based comparisons; approved scenario-specific platform differences only. Explicit non-prod access, synthetic fixtures, role mapping and cleanup. MCP execution is off by default. |
| §13 | Local runner/Allure evidence; sanitized execution report, traceability, status and completion summary. No Jira, Confluence or CI publication. |

Confirm the reference version, test coverage denominator, platform difference and
normalization rules, accessible names, roles, data/clock setup and access before a
live pilot. Track unavailable dependencies, manual tasks, localization,
inter-application behavior, performance and visual sign-off as gaps, not passes.
Keep thresholds provisional until the strategy and exclusions are agreed.

## Open strategy points (decide before building tooling)

1. **Test data provisioning.** Both systems must start each scenario from the
   same business state. Today only a fixture label is pinned; nothing seeds or
   resets data in Appian or the target. Decide the mechanism per system (seed
   scripts, API setup, migrated snapshot) and its owner; until then a comparison
   proves only that both runs used the same label.
2. **Observed-value comparison.** Comparison is per scenario pass/fail. Parity
   practice also captures the business values each system shows and diffs them
   (with agreed normalization for non-behavioural fields), so a weak assertion
   cannot hide a difference. Decide which outputs are captured and how
   `OBSERVED` results are normalized.
3. **Test levels.** The suite is UI end-to-end on both systems, which is slow
   and brittle on generated Appian markup. Decide where rule and contract
   checks may run below the UI (Appian web APIs or MCP where allowed, target
   REST) and keep UI for the main journeys; drivers would then gain API adapters.
