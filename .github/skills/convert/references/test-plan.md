# Test plan: acceptance criteria per unit

The criteria are what the unit tests of the converted unit must prove. The test author names each test after the
criterion it proves (`AC2: ...`), so the report can say "criteria proven: x/y".

## Inputs

The unit's source (about the first 12 000 characters), its exported names, the existing tests the oracle stage
classified `port`, the behaviour-suite tests on its route (frontend) or the recorded exchanges of its routes
(backend), and the decisions that affect it.

## Format `test-plans/<unit>.json`

```json
{
  "unit_id": "cart-store",
  "criteria": [
    {
      "id": "AC1", "priority": "must",
      "given": "an empty cart", "when": "addItem is called twice with the same id", "then": "one line with quantity 2",
      "refs": ["addItem", "items"], "covered_by": null
    }
  ],
  "dropped": [], "error": null
}
```

## Validation (do it yourself, line by line)

- `id` matches `AC` plus one to three digits and is unique in the unit.
- `given`, `when` and `then` are non-empty and observable: inputs, outputs, state changes, calls, rendered results,
  errors. Not "uses signals" or "calls the repository once".
- `priority` is `must` or `should`; most important first; 3 to 8 criteria.
- `refs` is non-empty and **every ref occurs as an identifier in the unit's code** (grep it). A criterion with a ref
  that does not occur is dropped.
- `covered_by` is the name of an existing test of the unit or null.
- Dropped criteria are listed in `dropped` with the reason. If no criterion survives, correct the errors once. If it
  still fails, write the file with `error` set and tell the user.
