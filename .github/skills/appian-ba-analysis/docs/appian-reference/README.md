# Appian reference for inventory and analysis

These are definition lists of Appian building blocks, grouped the way the Appian documentation groups them. They are meant for:
- classifying objects in an inventory (Pass 1)
- reading process models (node types, gateway rules, write paths)
- reading SAIL code (components, what they save, where logic sits)
- reading an Appian export ZIP (how each object is encoded)

| File | Covers | Verified against | Status |
|---|---|---|---|
| [design-objects.md](design-objects.md) | 30 design object types in 7 categories, plus the legacy Query Rule, plus the non-index types of the registry (Application, Plug-in, User, process model folder, sub-objects and runtime items) | Each object's own page, Appian **26.10** ([index](https://docs.appian.com/suite/help/26.10/design-objects.html)) | ✅ Every row read from its page. Two rows rest on overview pages only: Site (the site object page was not fetched) and Robotic Task (the RPA page has no definition). |
| [process-nodes-and-smart-services.md](process-nodes-and-smart-services.md) | 13 workflow nodes, 14 process model concepts, every current smart service, the deprecated list | Each node's own page, Appian **26.10** ([index](https://docs.appian.com/suite/help/26.10/Smart_Services.html)) | ✅ Every row read from its page. 35 of the 42 deprecated entries come from the index only. |
| [sail-components.md](sail-components.md) | SAIL UI components in 9 categories, with function names, old versions, what each saves, and limits | Each component's own page, Appian **24.4** ([index](https://docs.appian.com/suite/help/24.4/SAIL_Components.html)) | ✅ 100 components. ⚠️ The 19 pickers and browsers are from the index only, and their function names are not verified. |
| [export-xml-encoding.md](export-xml-encoding.md) | How the ICP export (Appian 21.4.400.0) encodes each object type, process node, reference, role map and the import customization file; plus what the docs say about packaging | Mostly **observed in the real ICP export**; section 9 is from the docs ([deployment pages](https://docs.appian.com/suite/help/26.10/Deploy_to_Target_Environments.html)) | ✅ for ICP. The docs do not describe the ZIP layout or the export log, so no docs source exists for that part. |
| [`_raw/`](_raw/) | Raw per-page notes: URL, quoted definition, parameters or inputs and outputs, permissions, behavior, contradictions on the pages | — | The evidence behind the files above |

## Used by

The inventory agent (`agents/appian-inventory/appian-inventory.agent.md` and its knowledge pack in `agents/appian-inventory/`) reads these files **by entry** (searching for a function name, node `local-id` or object type), never whole. `export-xml-encoding.md` is the one file it reads fully, in Passes 0–1.

## Version-priority rule

1. **MCP is the primary source** (live research in `docs/mcp/research`, tool parameters and responses in `docs/mcp/tool-spec.json`, which is derived from the vendor server source; plugin 26.6.100). Where code and research JSON differ, the code wins and the research file is flagged in `docs/mcp/tool-spec-gaps.md`.
2. **Docs second.** Appian docs 26.10 (SAIL 24.4) describe the objects; they do not describe export encoding.
3. **For facts that exist only in exports, the newest application wins.** Older-version specifics (the ICP export is Appian 21.4) are kept, labelled **legacy** (`docs/dictionary/legacy-export-evidence`, sheet `ICP Legacy (v21.4)`).
4. The single object-type list is `docs/dictionary/type-registry.json`. Every other list (dictionary, design-objects.md, coverage matrix, agent schema enum) must be a subset or a rendering of it.
5. Real object names in these docs are allowed only as observed evidence from a named application and version (ICP 21.4 export; NZC, W0102ER, MyTestApp via plugin 26.6.100). Illustrative examples use neutral placeholders and are marked illustrative. Target-technology hints are optional and live in `docs/optional-target-hints/`.

## Conventions

- **Every row links to its source page.** Definitions in quotes come from that page.
- **Contradictions are kept, not resolved.** Where an Appian page says two different things (e.g. the order in which gateway conditions are evaluated), both are recorded and marked *(Appian page contradicts itself)*.
- **Our additions are labelled.** Migration hints are marked *Inventory:* or *Hint:*, or sit in sections titled "migration guidance". They are not Appian text.
- **Observed vs documented.** `export-xml-encoding.md` describes what one real export contains. It is not an Appian specification, so check it against any other export before relying on it.
- **Fetch method.** Most pages were read as raw HTML. A few SAIL batches (layouts, inputs, selection, display, charts, links and grids) went through a summarizing fetch tool, so their quotes may differ slightly in wording. The raw note files say which method was used.
- **Version gap.** The docs are 24.4 (SAIL) and 26.10 (everything else). ICP is Appian 21.4. Many components and smart services came later, older exports use versioned names such as `_19r1` and `(23.2)`, and old nodes keep their old behavior until they are replaced.

## Open gaps

1. SAIL pickers and browsers: their component pages are not fetched yet.
2. The 35 deprecated smart services without a stated replacement: their own pages are not fetched.
3. The Site object's own configuration page.
4. Export encoding for node and object types **not present in ICP** (timer, message and rule events, OR and Complex gateways, subprocesses, decisions, web APIs, translation sets, portals…): re-check against another export.
5. The meaning of `cleanup-action` values 1 and 2 in process models (not documented): open question for the Appian SME.
6. Security: the delivered `Customization File.properties` holds an active, plain-text access key ID (value not copied into these files). Ask the Security owner.
