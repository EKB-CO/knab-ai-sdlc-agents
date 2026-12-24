# Engineering principles

Apply pragmatically to any design or code change.

## SOLID
- **Single responsibility:** one reason to change; if describing it needs "and", split it.
- **Open/closed:** extend through new types where variation already exists; build no extension points for variation that does not.
- **Liskov:** subtypes honour their supertype's contract; prefer composition over inheritance.
- **Interface segregation:** small, role-focused interfaces, only at real boundaries.
- **Dependency inversion:** abstract module and infrastructure boundaries (database, HTTP clients, clock, messaging). Inside a module depend on concrete classes.

## DRY, YAGNI, KISS
- Remove duplicated *knowledge* (a rule stated twice), not code that merely looks alike. Extract a shared abstraction on the third occurrence.
- Build only what traces to a ticket, requirement or documented non-functional need. No configurability, plug-in points or generic frameworks "for later".
- Choose the simplest design that meets the requirement; prefer language/framework features over custom code.

## Choosing patterns
- Name the problem the pattern solves in this codebase; consider the plain alternative (a method, class or record) and say why it is insufficient.
- Architectural patterns need a recorded decision (ADR); local ones get one line in the PR or task log.
- Defaults: constructor injection, structure matching the approved architecture, records for immutable data, `java.time`, Streams where clearer than loops.

## Optimisation
Do not optimise, cache, parallelise, go reactive or add asynchronous messaging on speculation. Optimise only against a measured shortfall and record the measurement and change.
