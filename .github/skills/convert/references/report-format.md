# Report

The report states what was measured. It does not estimate, round up or reassure.

## `metrics.json`

Collect values from the stage evidence, never from memory. Unmeasured values are `null` with a `note`.

```json
{
  "slice": "storefront-cart",
  "kind": "react-angular",
  "sections": {
    "conversion": { "units_total": 12, "units_done": 11, "units_needs_human": 1, "build_passed": true },
    "behaviour": { "oracle_tests": 24, "oracle_passed": 24, "visual_pass": 9, "visual_warn": 0, "visual_fail": 0, "final_verify": "passed" },
    "logic": { "mode": "app", "endpoints_total": 47, "endpoints_converted": 47, "functions_total": 71, "functions_converted": 44, "functions_excluded": 27, "rules_total": 38, "rules_converted": 38 },
    "tests": { "coverage_lines_before": 0.0, "coverage_lines_after": 0.91, "coverage_branches_after": 0.88, "criteria_proven": 31, "criteria_total": 34, "quarantined": 2 },
    "code_quality": { "checks_run": 6, "checks_failed": 0, "exemptions": [] },
    "dependencies": { "decisions": 9, "escalated": 1, "advisories": 0 },
    "process": { "repair_rounds": 14, "gates_decided": 3, "source_integrity": "clean" },
    "model_usage": { "tokens": null, "note": "not measured in Copilot sessions" }
  },
  "needs_human": ["u-checkout-form"],
  "quality_gates_the_original_lacked": ["lint", "coverage"],
  "limits": ["WebSockets not probed"]
}
```

`dotnet-spring` also has `"contract": { "exchanges_har": 0, "exchanges_live": 0, "exchanges_code": 0 }` in `sections`, counted
from `evidence` in `oracle/contract.json`.

Also record, where measured: bundle size, dependency count and advisories, code complexity and duplication,
Lighthouse scores. Do not add a section for something you did not measure.

## `report.md`

1. **Summary** (between `<!-- summary -->` and `<!-- /summary -->` markers): 3 to 6 bullets, then one line
   `Needs attention: ...`. Every number in it must be present in `metrics.json` (percentages may be the ratio times 100).
2. **Before and after table**: baseline of the original versus the converted target, per section, with `n/a` for
   unmeasured.
3. **What was transferred** (backends): the `logic` numbers, then every exclusion and every `not_recorded` with its reason,
   from `logic-ledger.mjs summary`. Say first whether this is the whole application or which part of it.
4. **Needs human**: units, quarantined tests, open high findings, exemptions, floor gaps, unresolved questions.
5. **Quirks and deviations**: behaviour reproduced on purpose, recorded deviations, and the `transport` differences of
   `probe` as a short table (request, original, Spring).
6. **Source integrity**: baseline file, last check status (`clean`, `drift`, `missing` or `skipped`) and any
   changed/added/removed paths. A drifted source cannot support an unqualified equivalence claim.
7. **Limits**: what the oracle does not cover. .NET: the original was never started. With derived exchanges, say here and in
   the Summary how many, and call their result "matches the contract derived from code", never "same behaviour as the original".
8. **Reproduce**: the commands that rebuild, test, replay the oracle and check source integrity.

Run `check-report-numbers.mjs`; fix the text, not the metrics, until it passes. Then write `gates/final.md` listing the
evidence in reading order.
