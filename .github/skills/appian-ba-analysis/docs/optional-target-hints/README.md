# Optional target-technology hints

**These files are optional.** The target stack for the migration is not decided. The core reference data (`docs/dictionary`, `docs/mcp`, `docs/appian-reference`) is therefore technology-neutral and never needs anything from this folder.

The content here was removed from the core research files so that it is not lost. It assumes a Java / JPA target and may be wrong for any other stack.

| File | What it holds | Original location |
|---|---|---|
| `java-type-map.json` | 58 entries: Appian type -> Java type (`java_type`, `javaType`, `javaMapping`, `java_target`) | `docs/mcp/research/mcp-enums.json`, `interface-input-types.json` |
| `enum-migration-notes.json` | 14 entries: per-value `migration_note`, per-tool `migration_implications`, `key_for_migration`, and three sentences that were rewritten neutrally in core (the original text is kept under `value`, the replacement under `replacedBy`) | `mcp-enums.json`, `mcp-reference-data.json`, `interface-input-types.json`, `validation-notes.json` |

Every entry carries `file` and `path` (JSON path) so it can be put back or mapped onto a different stack.

How to use: an agent that has been told the target stack **is** Java may read these files as hints. Any other stack should ignore them or replace them with its own `<stack>-type-map.json` in a sibling folder. Do not copy values from here into the dictionary, the registry or the inventory.
