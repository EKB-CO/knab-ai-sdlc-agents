### F-001: Short imperative name

- **Type:** api | ui-workflow | batch-job | message-handler | report | integration | cross-cutting
- **Work unit:** WU-001
- **Status:** confirmed | ambiguous
- **Complexity:** S | M | L (rules, branches, integrations)
- **Actors / triggers:** who or what starts it, and how
- **Source:** `path/File.cs:12-88`, `path/Other.cs:5-40`

**Behaviour**
What happens, in business terms, in order.

**Inputs**
Name, type, constraints, source (request, config, database).

**Outputs and side effects**
Response, persisted changes, emails, files, events, external calls.

**Business rules**
1. Rule stated precisely, with the condition and outcome. (`path:line`)
2. ...

**Validation and error behaviour**
Which inputs are rejected, with which messages or codes.

**Data touched**
Entities / tables / fields, read or written.

**Security**
Authentication, roles, ownership checks.

**Depends on**
Other features (F-###) and cross-cutting features.

**Existing tests**
Test names and locations, if any.

**Quirks and open questions**
Suspected defects, undocumented behaviour, `Q-###` references.
