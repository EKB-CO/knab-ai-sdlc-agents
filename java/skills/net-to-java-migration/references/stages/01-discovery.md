# Stage 01: Discovery (technical-lead)

Template: [codebase map](../../templates/artifacts/01-codebase-map.md). Output: `01-discovery/codebase-map.md`.

1. Enumerate solutions, projects, target frameworks, project and NuGet references; count files/lines.
2. Identify layers and dependencies (Mermaid diagram).
3. List **every** entry point by searching, not sampling: controllers/minimal APIs, gRPC/WCF/SOAP, message consumers, background/scheduled jobs, CLI commands, UI handlers, startup hooks.
4. List data and integrations: ORM/ADO/Dapper/stored procedures, migrations, caches, queues, file systems, external APIs, email/SMS, identity providers.
5. Cross-cutting: authn/authz, validation, logging, configuration/secrets, error handling, localisation, DI root, middleware.
6. For significant NuGet packages note the Java candidate from [mapping](../mapping.md); mark those with none.
7. Unsupported/risky technology (WinForms, WPF, COM, registry, Windows services, IIS modules, WCF, Web Forms, Razor, native interop, reflection-heavy/generated/unmanaged code): impact and options.
8. Existing quality signals: tests, coverage, static analysis, docs, CI.
9. Split code into work units `WU-###` (paths, size, entry points), each small enough to read fully in one pass.
10. Record risks and open questions.

Exit: every in-scope project is in exactly one work unit; every entry point listed; unsupported tech has an impact statement. Do not extract features or propose Java architecture.
