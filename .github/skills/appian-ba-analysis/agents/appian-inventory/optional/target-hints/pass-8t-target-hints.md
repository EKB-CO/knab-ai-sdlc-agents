# Pass 8t (OPTIONAL): target hints

Run only when the target technology is decided **and** the requester asks for hints. Not part of the core passes; the core inventory is complete without it, and nothing in the core validator requires it.

## Rules

1. Write all output to the overlay file `inventory/<prefix>/target-hints.json` (shape in `README.md`, check in `schema/target-hints.schema.json`). Never write `hint`, `component`, `postgresType` or any technology name into `inventory.json`.
2. Use the mapping file for the chosen stack (`java-mapping.md` is the only one shipped). Every entry is a hint for the Architect, not a decision.
3. Keys use inventory IDs (`OBJ-0001`, `SM-01`) or names (CDT/table, field, constant key, plugin id), so the overlay can be re-applied after the inventory is regenerated. IDs are stable (see the schema doc).
4. Reproduce legacy behavior, defects included (agent rule 9). A hint never proposes a fix.
5. The inventory holds no assessment (no disposition, complexity or risk rating, decision D29); do not add one here. A hint is a hint, never a rating.

## What to produce

| Overlay section | Content |
|---|---|
| `objects.<OBJ-id>` | `hint` (one line: target construct), `component` (target component name or kind) |
| `dataModel.<cdt or table>.<field>` | `postgresType` (or the target column type), with a reason when a source type does not map 1:1 |
| `stateModels.<SM-id>` | one-line hint, including whether concurrent writers make versioned updates necessary (this is where the former core field `needsOptimisticLocking` now lives; evidence: the state-model problem of type race-condition) |
| `configuration.<key>` | where the value lives in the target (property, secret store, reference table); constants changed at runtime need a store or sequence |
| `plugins.<id>` | replacement hint (library, platform service, custom code); one decision per plugin |

## Downstream

If the overlay exists, `tools/build_report.py` and `tools/inventory_to_xlsx.py` may add the optional "Target hints" section and sheet (`outputs/report-structure.md`, `outputs/xlsx-layout.md`). Without it they omit them.
