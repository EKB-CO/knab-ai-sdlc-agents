# Package layout (standardized)

| Folder | Content |
|---|---|
| `agents/` | Agent definitions and their knowledge packs (neutral, application-independent). `agents/appian-inventory/optional/` holds optional target-technology material, outside the core logic. |
| `tools/` | Application-independent scripts (parse, candidates, merge, validate, report, xlsx, evidence check). `tools/dictionary/` builds the dictionary workbook. |
| `docs/` | Reference data: `appian-reference/`, `dictionary/`, `mcp/` (tool spec, research, coverage matrix). |
| `testing/<APP>/` | Everything about one sample application: `export/`, `inventory/`, `work/`, `fixtures/` (sample-specific curated layer, used only for training, improvement and proving reference data), `user-stories/`. |
| `Appian MCP Server/` | Vendor package (untouched). |
| `S0.*` | Original stage folders, kept untouched until the new layout is accepted. |

## What is where in `docs/`

| Path | Content |
|---|---|
| `appian-reference/` | Markdown reference (design objects, process nodes, SAIL, export encoding). Version-priority rule in its README. |
| `dictionary/type-registry.json` | The one canonical object-type list (union of all sources). |
| `dictionary/appian-objects-dictionary.xlsx` | Dictionary workbook (built by `tools/dictionary/build_dictionary.py`). |
| `dictionary/verification-report.md` | (archived: `archive/docs/dictionary/`) Checks of the dictionary against research data and server source. |
| `dictionary/legacy-export-evidence/` | Appian 21.4 (ICP) findings, labelled legacy. |
| `mcp/tool-spec.json`, `mcp/read-only-allowlist.txt`, `mcp/tool-spec-gaps.md` | All 166 MCP tools from the vendor source, the verified read-only list, and the source comparison. |
| `mcp/research/` | Live research JSON (plugin 26.6.100), technology-neutral. |
| `mcp/coverage-matrix/` | (archived: `archive/docs/mcp/coverage-matrix/`) HTML tools-by-type matrix. |
| `optional-target-hints/` | Optional target-stack hints (Java/JPA) moved out of the core files. |
