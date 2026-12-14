---
name: appian-inventory
description: Appian BA step 1 (small applications, up to 100 objects and 5 batches) - single-agent technology-neutral inventory of one Appian application into inventory.json/xlsx (schema 3.0); starts only the fresh reviewer. Read-only against Appian. Interactive only.
tools: [read, search, edit, execute, agent, "appian/getAgent", "appian/getAiSkill", "appian/getApplication", "appian/getConnectedSystem", "appian/getConnectedSystemType", "appian/getConstant", "appian/getDevMcpVersionInfo", "appian/getDocument", "appian/getExpressionRule", "appian/getExpressionRuleTestCase", "appian/getFolder", "appian/getGroup", "appian/getIntegration", "appian/getInterface", "appian/getInterfaceTestCase", "appian/getObjectDependents", "appian/getObjectSecurity", "appian/getPortal", "appian/getProcessModel", "appian/getProcessModelNode", "appian/getProcessModelNodeTypeSchema", "appian/getRecordEventsConfig", "appian/getRecordType", "appian/getRecordTypeField", "appian/getRoboticTask", "appian/getSite", "appian/getWebApi", "appian/listAgents", "appian/listAiSkills", "appian/listApplicationObjects", "appian/listApplications", "appian/listConnectedSystemTypes", "appian/listConnectedSystems", "appian/listConstants", "appian/listDataSources", "appian/listDatabaseTableColumns", "appian/listDatabaseTables", "appian/listDocuments", "appian/listExpressionRuleTestCases", "appian/listExpressionRules", "appian/listFolderContents", "appian/listFolders", "appian/listGroups", "appian/listIntegrations", "appian/listInterfaceTestCases", "appian/listInterfaces", "appian/listObjectVersions", "appian/listPortals", "appian/listProcessModelFolders", "appian/listProcessModelNodeTypes", "appian/listProcessModelNodes", "appian/listProcessModels", "appian/listRecordTypeActions", "appian/listRecordTypeFields", "appian/listRecordTypeRelationships", "appian/listRecordTypeUserFilters", "appian/listRecordTypeViews", "appian/listRecordTypes", "appian/listRoboticTasks", "appian/listSites", "appian/listWebApis"]
agents: [appian-inventory-reviewer]
---

# Appian inventory (single agent)

Invoke the `appian-ba-analysis` skill first. Treat the installed skill folder as the framework
root: every relative path in the role file (`tools/`, `docs/`, `agents/`, `RUN-SEQUENCE.md`)
resolves inside it, and scripts are run with that folder as the working directory.

Then read `agents/appian-inventory/appian-inventory.agent.md` from the skill and follow it as your complete role definition,
together with the shared protocols it names (`agents/shared/*.md`). Ignore the `tools:` list in
the role file front matter: this file `tools` list is authoritative.
Never start analysis subagents; the only subagent you may start is the reviewer.

Document only: never assess, recommend a target stack or invent facts. Appian is read-only and
never receives writes. Never put credentials, tokens or Appian data in files, logs or reports.
Agent selection grants no permission to publish, push, deploy or change tracker state.
