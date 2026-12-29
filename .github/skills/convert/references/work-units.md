# Work units

## plan.json

```json
{
  "kind": "react-angular",
  "units": [
    {
      "id": "cart-store",
      "kind": "store",
      "source_files": ["apps/storefront/src/store/cart.ts"],
      "target_files": ["apps/storefront-angular/src/app/store/cart-store.ts"],
      "depends_on": ["money-utils"],
      "mapping_rules": ["general", "store"],
      "decisions": ["state.global-store"],
      "route": null
    }
  ],
  "skipped": [{ "path": "apps/storefront/src/setupTests.ts", "reason": "test support file" }],
  "handoff_gaps": [],
  "order": []
}
```

`route` links a frontend unit to the route(s) whose behaviour tests it completes (used for incremental checks).
`order` is filled by `unit-order.mjs --write`. Backend units carry `resource` instead: the group that is checked together.

## Frontend (React or Appian UI to Angular)

- One unit per source file. Kind from the inventory: `module`, `api`, `store`, `hook`, `component`, `page`, `routing`
  (Appian: `interface`, `page`, `task-form`, `record-view`, `routing`).
- Target paths in Angular naming: `src/app/pages/checkout-page.ts`, `src/app/store/cart-store.ts`,
  `src/app/shared/<package>/...` for workspace packages. Angular 20+ class naming has no `Component` suffix.
- `depends_on` from internal imports (packages and barrels resolved). Order of phases: utilities, API, stores,
  hooks, components, pages, routing.
- An entry file that also holds the application (a component that renders others or calls the API) is converted;
  a pure bootstrap file is skipped.
- Strict parity (`quality.parity: strict`, default): stylesheets the client imports are copied by the scaffold to
  `original-styles/` and listed in `angular.json`; components keep the original elements, classes and texts.

## Backend (Node, .NET, Appian logic to Spring)

- Entity units first: one per table (entity plus `JpaRepository`, `@IdClass` or `@EmbeddedId` for composite keys),
  from the introspected schema, never from ORM models. Then split by discovered responsibility, not merely by source
  file. A single `Program.cs`, Minimal API file or route module that contains payload shapes, SQL/data access,
  validation, business rules and route handlers becomes separate `dto`, `repository`, `service` and `controller`
  units with dependencies between them. Route/controller units are thin adapters only.
- Never create a combined backend unit such as `api-and-services`, `controller service repository`, `all-in-one` or
  any unit that targets `Application.java`. `Application.java` is scaffold-owned bootstrap code only.
- A whole application has one `GlobalExceptionHandler`, one unit for shared configuration, and per resource its DTOs,
  repository, service and controller. Pure calculations and scheduled jobs are units of their own.
- Skipped with reason, one file per entry: tests, tooling config, the entry point (becomes `Application.java`), connection
  pools (become `application.yml`), ORM entity files (replaced by schema entities).
- Order: entities, DTOs, repositories, services, middleware, controllers, global.
- Package layout `<package_root>.<kind>` with one top-level type per file.
- Run `<spring>/scripts/validate-backend-plan.mjs` for backend plans; fix every reported error before the plan gate passes.
- Appian logic additionally: `module` (constants), `client` (integrations), `service` (expression rules of one
  folder), `process` (the bean for a BPMN file), `security`. .NET additionally `facade` and `client`.

## Rules attached to a unit

The `sources/<source>/mapping-rules.md` (Spring kinds: `<spring>/sources/<source>/mapping-rules.md`) lists rules with `when` conditions (kinds, hooks, imports, features).
Attach every rule whose condition matches the unit's facts, plus the rules without `when`. List ids only in
`plan.json`; the converter reads the text. Decisions: attach the capability keys for packages the unit imports.
