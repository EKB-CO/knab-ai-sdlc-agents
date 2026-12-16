# Project-context review

Goal: find where the converted unit is wrong or risky given how the rest of the project uses and defines things, with
proof from both sides.

## Evidence file `review/evidence/<unit>.md`

```text
S1 apps/storefront/src/store/cart.ts:12-30  export function addItem(...) { ... }          (source)
S2 apps/storefront/src/pages/Cart.tsx:40-44 cart.addItem(product)                          (source, caller)
T1 apps/storefront-angular/src/app/store/cart-store.ts:18-34  addItem(product: Product) { ... }   (target)
T2 apps/storefront-angular/src/app/pages/cart-page.ts:50-52   this.cart.addItem(p)               (target, caller)
D1 decisions.md state.global-store: Injectable service with signals                            (decision)
```

Gather rows with the code search of your client or `rg`: the unit's symbols, their callers and imports on both sides,
and the decisions that apply. Excerpts are at most about 1 000 characters. Never include secrets.

## Findings `review/findings.json` and `findings.md`

Each finding: `unit`, `title`, `detail`, `severity` (`high` | `medium` | `low`), `fixable` (true or false),
`source` (an `S` id), `target` (a `T` id). Rules:

- A finding without a valid `S` and `T` id is dropped. An id must exist in the unit's evidence file.
- At most 8 per unit, most severe first. No style opinions that the linters already enforce.
- `high`: behaviour differs from the source or an obligation is lost (validation, authorisation, transaction, error
  shape). `medium`: likely divergence in an edge case, unmapped dependency behaviour. `low`: maintainability.

## Repair

For each fixable finding, give the owning unit's converter the finding and its evidence. One repair per unit: apply,
run the unit check and the oracle tests that touch it, keep it only if both pass, otherwise revert and list the
finding as open. The reviewer never edits the target itself.
