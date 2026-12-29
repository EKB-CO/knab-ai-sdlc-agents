# .NET inventory (discovery)

Read the C# of the slice with `rg` and by reading; Never run `dotnet`: project files are read as text. Record in `inventory.json`:

- **Projects**: name, path, `TargetFramework`, package references (NuGet).
- **Routes**: method, full path (controller `[Route]` plus action attributes, or Minimal API `MapGet`/`MapPost`
  groups), controller and action, middleware or filters applied, env or config keys read, headers read, body shape
  (fields, types, required, BSON names), status codes the action can return, query parameters, SQL if any.
- **Models**: DTOs, records, entities with fields and attributes (DataAnnotations, FluentValidation rules).
- **Mongo collections**: collection name, model, file.
- **Services**: class, file, kind, constructor dependencies, public methods; DI registrations with lifetime.
- **HTTP clients**: named or typed clients, base URL config key; **outbound calls**: file, class, method, path, client,
  target, and `appian: true` when the path or base URL points at Appian (`/suite/webapi/`).
- **Config keys** read (`Configuration["X"]`, `IOptions<T>` sections) with file.
- **Entry points**: `Program.cs`, startup configuration, hosted services (note background work: not probed).
- **Facts for rule matching** per unit: `kinds` (`controller`, `dto`, `service`, `repository`, `client`, `facade`,
  `middleware`, `security`), `features` (`mongodb`, `sql`).
- Warnings: reflection-based registration, source generators, dynamic routes, anything the read could not resolve.

The list of routes, functions, messages, tables and jobs comes from `logic-ledger.mjs refresh`; describe the details here.

## Capabilities

Map NuGet packages and usage to keys in [capabilities](capabilities.md#package-to-capability). Unknown packages become
`unknown:<package>`.

## Facade detection

Routes whose path matches `^/mobile(/|$)` (case-insensitive) belong to the mobile facade. Record them separately; they
get the `facade` kind and the byte-identical rule.
