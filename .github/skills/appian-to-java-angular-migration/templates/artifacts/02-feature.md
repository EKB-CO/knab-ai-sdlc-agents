### F-001: Short capability name

- **Type:** site-page | record-view | action | process | integration | report | web-api | cross-cutting
- **User story:** As a <user>, I want <capability>, so that <benefit>.
- **Component:** C-001 (Appian folder/site grouping or cluster)
- **Status:** confirmed | ambiguous
- **Complexity:** S | M | L
- **Appian objects:** `ObjectName` (type, UUID), ... (from `appian/discovery/object-graph.json`)
- **Actors / triggers:** who or what starts it

**Behaviour** What happens, in business terms, in order.

**Inputs / outputs and side effects** Fields, records read/written, integrations called.

**Business rules** Numbered; cite the Appian object and expression location.

**Validation and error behaviour** Rejected inputs and messages.

**Security** Groups, record-level security, visibility (`security.roleMap`), PII fields.

**Depends on** Other features (F-###) and shared rules.

**Existing Appian tests** Names and locations; baseline result.

**Quirks and open questions** Suspected defects (reproduced, not fixed) and `Q-###`.
