# Process models to BPMN 2.0

The structure of a process (events, user tasks, gateways, timers, sub-processes, service steps, flows) is converted
mechanically so that it is exactly what the export says. You write the BPMN file and the bean for the logic inside
the steps. Engines that read BPMN: Operaton, Flowable, Camunda 8. Temporal and plain Spring are not BPMN: escalate.

## Names (must be stable and valid)

- XML ids: letters, digits, `-` and `_`, starting with a letter or `_`; replace anything else with `_`.
- Process key: the process name in camelCase (a leading all-caps acronym is lower-cased as a whole, for example
  `KYC_periodicReview` becomes `kycPeriodicReview`), made a valid XML id. Bean: `<key>Tasks`.
- Service step method: camelCase of `task <node id>`. Condition method: camelCase of `condition <from id> <to id>`.
- Sequence flow id: `flow_<from>_<to>` made a valid XML id.
- File: `src/main/resources/processes/<key>.bpmn20.xml`.

## Node mapping

| Appian node | BPMN element |
|---|---|
| `start` | `startEvent` |
| `end` | `endEvent` |
| `xor`, `and`, `or` | `exclusiveGateway`, `parallelGateway`, `inclusiveGateway` (`default` attribute for the default flow, not on parallel) |
| `timer` | `intermediateCatchEvent` with `timerEventDefinition/timeDuration` (ISO-8601 duration from `delay`, default `P1D`) |
| `subprocess` | `callActivity` with `calledElement` = key of the called process |
| `userTask` | `userTask`: candidate group from `assignee="group:<uuid>"`, due date from `deadline`, form key from `interface` |
| `scriptTask`, `smartService`, `writeToDataStore` | `serviceTask` calling `${<bean>.<method>(execution)}` |
| anything else | a plain `task` with a comment `unknown Appian node type X`, and an open question |

Conditional flows carry `conditionExpression` `${<bean>.<conditionMethod>(execution)}`; default flows have no condition and
need no method.

## Engine specifics

- Operaton: namespace prefix `camunda`, `http://camunda.org/schema/1.0/bpmn`; `camunda:expression`,
  `camunda:candidateGroups`, `camunda:dueDate`, `camunda:formKey`.
- Flowable: prefix `flowable`, `http://flowable.org/bpmn`; same attribute names.
- Camunda 8: prefix `zeebe`, `http://camunda.org/schema/zeebe/1.0`; service tasks use
  `<zeebe:taskDefinition type="<key>.<method>"/>`, user tasks `<zeebe:userTask/>` with `zeebe:assignmentDefinition
  candidateGroups` and `zeebe:taskSchedule dueDate`.

Document shape: `<definitions xmlns="http://www.omg.org/spec/BPMN/20100524/MODEL" xmlns:<prefix>="<ns>"
targetNamespace="urn:conv:appian:<key>" id="Definitions_<key>">` with one `<process id="<key>" name="..."
isExecutable="true">` holding the elements, then the sequence flows.

## Validate before you convert the bean

Exactly one start node, at least one end node, every flow's source and target is a node. Report problems; do not
repair the export silently.

## The bean

Input for the converter of the `process` unit: process name, key, bean name, variables (name and type), each service step
with its id, type, name and the SAIL expressions and attributes inside it, each condition with its flow and expression,
the default flows. The bean follows the `process` rule in `mapping-rules.md`.
