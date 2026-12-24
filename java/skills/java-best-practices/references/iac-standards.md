# Infrastructure-as-code, container and CI standards

Apply when a task touches `Dockerfile`, compose files, IaC modules or CI workflows. Tooling comes from the approved architecture (typical: Terraform, Docker, GitHub Actions).

- All infrastructure the application needs is code under the approved infra path; no manual console steps. Scope follows the architecture's infrastructure design; add no platforms it did not call for.
- Pin tool, provider, base image and action versions; never `latest`.
- Parameterise per environment through variables; no environment-specific values or secrets in code, state examples, images or CI logs. Reference secrets by name from the platform secret store.
- Containers: multi-stage build, non-root user, minimal runtime image, health check, configuration through environment variables.
- Provide a local environment (for example Docker Compose) for dependencies so developers and integration tests share it.
- Keep modules small and named for what they provide; no generic module library.
- Validate in the task (format check, validate, image build, workflow lint where available). Never apply to real environments; a human decides when to apply.
- Document each environment variable and output in the runbook.
