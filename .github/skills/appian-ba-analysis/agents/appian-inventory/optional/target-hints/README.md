# Optional appendix: target hints

**This folder is optional and sits outside the agent's core logic.** The inventory agent, the schema and the catalogs are technology-neutral because the target technology is not decided. Nothing here is read during Passes 0 to 9 unless a human explicitly asks for target hints after a target stack has been chosen.

| File | Purpose |
|---|---|
| `java-mapping.md` | Example mapping from Appian objects to one concrete stack (moved from `catalogs/`) |
| `pass-8t-target-hints.md` | Optional pass that writes the overlay file |
| `../../schema/target-hints.schema.json` | JSON Schema of the overlay file |

## Overlay file `<PROJECT>/apps/<APP>/inventory/target-hints.json`

Technology-specific hints live in a separate file next to `inventory.json`, keyed by inventory IDs, so the core inventory stays neutral and the hints can be regenerated or replaced for another stack without touching `inventory.json`.

```json
{
  "schemaVersion": "2.2",
  "objects": { "OBJ-0001": { "hint": "", "component": "" } },
  "dataModel": { "<cdt or table>": { "<field>": { "postgresType": "" } } },
  "stateModels": { "SM-01": "<hint>" },
  "configuration": { "<key>": "<hint>" },
  "plugins": { "<id>": "<hint>" }
}
```

Only `schemaVersion` is required; every section is optional. The key `postgresType` is historical (it was a core field before schema 2.2); for another database keep the key and put that database's type in it, or add a sibling key (extra properties are allowed).

Since schema 3.0 the concurrency hint `needsOptimisticLocking` (formerly a core field of state models) belongs here, as text under `stateModels`. The inventory core holds no hint of any kind.

History: before schema 2.2 these values were core fields (`objects[].target.hint`, `objects[].target.component`, `dataModel[].fields[].postgresType`, `stateModels[].targetHint`, `configuration[].targetHint`, `plugins[].replacementHint`). An upgrade from 2.1 moves them into this overlay.
