---
applyTo: "**"
---

Change only the requested scope and preserve unrelated work. Never commit secrets,
logs or disposable runtime state. Intentional source-managed agent/pipeline
configuration changes require the same review as code; do not treat them as caches.
Do not commit, push, publish or dispatch jobs without authorization.

Use the project-approved output contract. The detailed
[scope/git guide](common/scope_and_git_hygiene.md) describes legacy headless
development/rework conventions; read it only when relevant, and resolve its
project/pack assumptions before applying it.
