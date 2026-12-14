---
applyTo: "**/Dockerfile,**/docker-compose*.yml,**/*.tf,**/infra/**,**/.github/workflows/**"
---

Pin tool, provider, image and action versions (never `latest`); no secrets or
environment-specific values in code; non-root multi-stage containers with health
checks. Validate but never apply to real environments. Workflow changes need the
ticket to ask for them. Details: `java-best-practices` skill, `iac-standards.md`.
