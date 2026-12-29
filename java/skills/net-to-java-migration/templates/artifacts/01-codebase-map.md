# Codebase map

## Summary
One paragraph: what the system is, how it is hosted, how big it is.

## Solutions and projects
| Project | Type | Target framework | Files | Lines | Depends on |
|---|---|---|---|---|---|

## Dependency diagram
```mermaid
graph TD
  Web --> Application
  Application --> Domain
  Application --> Infrastructure
```

## Layers and boundaries
Short description per layer and the rule that governs dependencies between them.

## Entry points
| Kind | Name | Location | Notes |
|---|---|---|---|
| HTTP | | path:line | |
| Job | | | |
| Consumer | | | |

## Data and integrations
| Kind | Technology | Location | Notes |
|---|---|---|---|
| Database | SQL Server / EF Core | | |
| External API | | | |

## Cross-cutting concerns
Authentication, authorisation, validation, logging, configuration, error handling, DI composition root, middleware.

## NuGet packages and Java candidates
| Package | Purpose | Java candidate | Notes |
|---|---|---|---|

## Unsupported or risky technology
| Technology | Where | Impact | Options |
|---|---|---|---|

## Existing quality signals
Tests, frameworks, static analysis, documentation, CI.

## Work units
| ID | Name | Paths | Size (files/lines) | Entry points |
|---|---|---|---|---|
| WU-001 | | | | |

## Risks and open questions
| ID | Item | Impact | Owner |
|---|---|---|---|
| Q-001 | | | |
