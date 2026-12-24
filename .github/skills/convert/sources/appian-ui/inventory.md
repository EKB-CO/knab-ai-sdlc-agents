# Appian UI inventory (discovery)

From the export (and, if available, Appian MCP evidence saved as files). Record in `inventory.json`:

- **Sites**: name, URL stub, pages (name, target interface or record list, visibility groups).
- **Interfaces**: name, folder, inputs (`ri!name`, type, required), component tree (layouts, fields, grids, buttons,
  charts, dialogs), the SAIL definition, local variables (`local!`), rule calls (`rule!Name`), `saveInto` / `a!save` chains.
- **Record views and record lists**: record type, list and summary views, actions.
- **Task forms**: the `interface` attribute of process-model user tasks: the interface, the process, the task name,
  assignee group, outcome buttons (approve, reject, escalate...).
- **Security**: groups that see sites and interfaces.
- **Unit kinds**: `interface`, `page`, `task-form`, `record-view`, `routing` (the site structure becomes the route table).
- **Features** per unit for rule matching: `form`, `grid`, `dialog`, `chart`, `local-vars`, `rule-calls`, `save-into`.
- **Capabilities** for decisions: `ui.component-library`, `ui.grid`, `ui.form`, `ui.modal`, `ui.date-picker`, `ui.select`,
  `routing.client`, `state.local`, `data.http`, `security.groups`, `bpm.human-task`.

Appian component to the units of the UI that the slice needs: take only the interfaces reachable from the slice's pages,
sites and task forms. Interfaces called from outside the slice are context.

Record unmapped SAIL components and functions as open questions with the interface name.
