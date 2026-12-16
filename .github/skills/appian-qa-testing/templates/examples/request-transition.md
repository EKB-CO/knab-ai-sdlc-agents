# Example: approve a seeded request

This is a pattern for scenario writers and automation authors, not an
executable test. Use a request and expectations from the released story.
Provision an independent synthetic request in `Submitted` for each scenario
and system. The example verifies a visible transition, not backend persistence
or enforcement of the Approver role.

## What QA reviews

**Approve a submitted request**

**Actor:** Approver · **Fixture:** `approval-ready`

```gherkin
Given I open "Prepared request"
And the request in "Request details" shows "Submitted"
When I choose "Approve"
Then I see "Approved" for the request in "Request details"
```

Create the scenario in the catalog and let `qa.py features` generate the
Gherkin. Do not edit the generated feature. Both assertions check the same
fixture reference. The second must fail if only another request is approved
or if the expected text appears elsewhere on the page.

## What the automation author maps

Example `profiles/<APP>.json` with illustrative paths and accessible names.
Replace them with reviewed mappings; `{}` below is an anonymous demo role,
not proof that access controls work.

```json
{
  "systems": {
    "appian": {
      "pages": {"Prepared request": "/requests/REQ-001"},
      "labels": {"Request details": "Case details", "Approve": "Approve"}
    },
    "java": {
      "pages": {"Prepared request": "/loan-requests/REQ-001"},
      "labels": {"Request details": "Request summary", "Approve": "Approve request"}
    }
  },
  "roles": {"Approver": {}},
  "fixtures": {"approval-ready": {"requestReference": "REQ-001"}},
  "platformDifferences": {}
}
```

Both platforms need one named region containing the reference and the state
as visible text. If either interface does not expose a reliable identity,
record a blocker rather than falling back to a page-wide text check.
