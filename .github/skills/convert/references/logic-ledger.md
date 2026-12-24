# Logic ledger: proof that all logic arrived

For backend slices. `.conversion/<slice>/ledger.json` lists what the **source text** contains and where each part went.
A script reads the source, so nothing depends on a model remembering a file. `conv-state.mjs close` refuses `discovery`,
`oracle`, `plan`, `convert` and `final-verify` while the ledger has a gap.

| Type | Node | .NET | Appian |
|---|---|---|---|
| `endpoint` | routes with mount prefix | Minimal API, controller and FastEndpoints routes | web APIs |
| `function` | functions and methods | methods, calculated properties | expression rules |
| `message` | error messages the application writes | the same | |
| `table` | `create table` | `create table`, `DbSet`, collections | `create table` |
| `job` | timers, cron | hosted services | |
| `constant`, `integration`, `step`, `datatype` | | | constants, integrations, process nodes, CDTs |
| `file` | a source file in which nothing was recognised | the same | |
| `rule` | added by you: a business rule inside a function | the same | the same |

## What each stage needs

| Stage | Needed | Found by |
|---|---|---|
| discovery | every item in the ledger; every file with functions, endpoints or steps read for rules (`reviewed`) | script, you |
| oracle | a recorded request per endpoint; every message seen in a recorded answer, else `not_recorded` with the reason | script |
| plan | a unit whose `source_files` has the item's file, or `excluded` | script |
| convert | endpoint: a controller mapping; message and table: present in the Java code; all others: `target` | script, you |
| final-verify | functions, jobs, rules, integrations, steps: `proof` | you |

## Commands

```sh
node <skill>/scripts/logic-ledger.mjs refresh .conversion/<slice>                  # read the source; keeps what you filled in
node <skill>/scripts/logic-ledger.mjs update  .conversion/<slice> patch.json       # fill in many items at once
node <skill>/scripts/logic-ledger.mjs check   .conversion/<slice> --stage convert  # every problem, one per line
node <skill>/scripts/logic-ledger.mjs summary .conversion/<slice>                  # counts and exclusions for the report
```

Never edit `ledger.json` by hand and never remove an item. Fill it in with a `patch.json` like this one. Its files, names
and rules are invented: use the item ids of your `ledger.json` and the rules you read in the source project.

```json
{
  "reviewed": { "src/services/items.js": "state changes, limits and a calculation; 9 rules added" },
  "rules": [
    { "file": "src/services/items.js", "line": 81, "name": "an item can be confirmed for 30 minutes",
      "target": ["service/ItemService.java#confirm"], "proof": ["ItemServiceTest#refusesExpiredItem"] }
  ],
  "items": {
    "function:src/services/items.js#confirmItem": { "target": ["service/ItemService.java#confirm"], "proof": ["items", "ItemServiceTest#confirmsItem"] },
    "function:src/db.js#camelRow": { "excluded": { "as": "framework", "reason": "Hibernate maps the columns" } },
    "message:src/app.js#Invalid request": { "not_recorded": "only for transport errors, which Spring answers itself" }
  }
}
```

- `target`: `File.java#member`. The path may be shortened from the left; the member must occur in the file.
- `proof`: a scenario name (`items` or `items/003`), an exchange id of `contract.json`, or `TestClass#method`.
- `excluded.as`: `framework` (Spring or a library does it: name what), `startup`, `tooling`, `unused` (no caller), and in a
  partial run `out-of-scope`. A whole-app run cannot exclude an endpoint, job or rule.

## Business rules: what a script cannot see

Read each source file line by line and add a `rule` for everything a colleague would call a rule: a calculation and its
rounding, a limit, a state change, who may do what, the order of effects, a transaction or lock, a default value, a sort order
that callers rely on. A rule is one sentence in business words with its file and line. A function without a branch,
calculation or write needs no rule. `reviewed` says in a few words what the file does and how many rules it gave.

## Limits

The script recognises text patterns. Routes with computed paths, reflection, conventional MVC routing and generated code
are listed under `unclear`: read those files, add what they contain as rules and note it in `reviewed`. A `target` proves that
a place exists, not that it is right: the scenarios, the tests and the function-by-function review do that.

`ignored` lists the files that were left out and why. Read it once: a business folder called `tests` is taken for tests. A
C# file whose name ends in `Test` is only ignored when it uses a test framework or is in a test folder.
