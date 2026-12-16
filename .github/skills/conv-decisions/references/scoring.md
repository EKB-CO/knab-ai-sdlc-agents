# Scoring rubric

Same inputs give the same ranking. Weights come from `decisions.weights` in the profile (default: compatibility
0.25, maintenance 0.15, adoption 0.10, security 0.20, licence 0.10, footprint 0.05, convention_fit 0.10,
precedent 0.05; they sum to 1.0). Total = sum of weight times score, rounded to four decimals.

## Scores per option kind (each 0 to 1)

- `builtin` (part of the framework): compatibility, maintenance, adoption, security, licence, footprint all 1.0.
- `custom` (we write it): compatibility 1.0, maintenance 0.6 (we maintain it), adoption 0.5, security 0.9,
  licence 1.0, footprint from the catalog.
- `package`: compatibility and footprint from the catalog judgement; the rest from facts:
  - **maintenance**: 0 if archived or deprecated. Otherwise the mean of the available signals: recency of the last
    publish, last repository push and last release (up to 180 days 1.0, 365 days 0.8, 730 days 0.5, older 0.2);
    `1 / (1 + open-to-closed issue ratio)` over issues opened in the last 90 days; `log10(contributors) / 2`
    capped at 1; `log10(1 + dependents) / 4` capped at 1; latest-version alignment (1.0 current, 0.5 older).
    No signals: 0.5.
  - **adoption**: `log10(weekly downloads) / 7` clamped to 0..1; unknown 0.5.
  - **security**: no known advisories 1.0, one or two 0.4, more 0, advisory data missing 0.5. With no advisories and
    an OpenSSF Scorecard: 0.75 times that score plus 0.25 times scorecard / 10.
  - **licence**: MIT, ISC, Apache-2.0, BSD-2-Clause, BSD-3-Clause, 0BSD, Unlicense 1.0; a denied licence 0 and the
    option is excluded; anything else 0.5 and flagged "needs review"; unknown is flagged.
- `convention_fit`: from the catalog (how well it fits the target's conventions).
- `precedent`: 1.0 if chosen before, 0 if rejected before, 0.5 none; 1.0 for the option the policy prefers.

## Exclusion

Excluded (no total): package in `packages_denied`; `packages_allowed` non-empty and the package is not in it;
licence denied by policy (defaults GPL-3.0, AGPL-3.0).

## Flags and escalation

Flags: `N known vulnerabilities`, `repository archived`, `deprecated`, `licence X needs review`, `licence unknown`,
`incomplete data: ...`, `excluded by policy`. Escalate on any flag of the chosen option, a margin below
`escalation_margin` between the top two, `review: always`, no options, or unknown capability.

## Worked layout of a record

List the options in a small table with the eight scores and the total, then the chosen option and one line why.
Show your arithmetic only for the top two; the rest may show the total.
