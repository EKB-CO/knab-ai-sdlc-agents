# Accounting reference

The user-provided source includes a stdlib Python prototype and synthetic ledger.
This bundle adapts the script to explicit input validation and unknown-data
handling; it does not claim the original live test or real provider costs apply.

## Normalized offline input contract

Ledger: object keyed by work-item/PR/run key, each value a list of rows:
`leg`, timezone-aware `at`, unique `id` within key when available, `model`,
`source`, optional `prompt`, `completion`, `cacheRead`, `requests`.
Numeric metrics must be finite and nonnegative. Missing/null metrics mean
unavailable, not measured zero. Rows are deduplicated by key + id, else key +
leg + timestamp; conflicting duplicates fail rather than hiding changed data.
Use `id` to distinguish simultaneous run segments.

For this schema only, `prompt` is uncached input, `completion` is output and
`cacheRead` is separately counted cached input. Normalize/verify runtime data
before use. `total` is not used to infer components. Cache writes/other charges,
premium requests and actual subscription invoices are not modeled.

Optional pricing: object keyed by exact model, with finite nonnegative
`input`, `output`, `cacheRead` rates per million tokens. No default-model fallback
or supplied list prices. Missing model price/components produce unpriced rows.
Computed cost is an estimate for priced, fully measured rows only; totals are
partial when any rows are unpriced or metrics unavailable.

## Script behavior

Required ledger and explicitly supplied pricing/history must be readable valid
files. Invalid schemas/metrics/timestamps/conflicting duplicates exit 2 with a
diagnostic. Alerts are data and exit 0, not job-failure or stop signals.
`--daily-budget` and `--key-budget` require user-selected nonnegative rates;
comparisons use only estimated priced costs. No hardcoded loop/cache thresholds.
`--history` merges a supplied existing ledger. `--write-history` explicitly writes
it; write failures are errors. `--output` explicitly writes JSON; otherwise stdout.

The bundled tests use synthetic prices/rows, not real model pricing. Keep history
retention, artifact ownership, publication and scheduling separate from this
offline report. Authorized CI may produce/archive reports; GitHub/Jira issue
creation, history publication or webhooks require separate validation/authority.

Use supported telemetry provenance and coverage flags. No ledger rows does not
prove no runs or no consumption. Unpriced rows and missing metrics must remain
visible; never call partial estimates actual billing.
