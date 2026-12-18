---
description: 'Author, modify, or lint per-service Helm charts and Kubernetes workload templates for AKS.'
applyTo: '**/charts/**'
---

# Helm Chart & AKS Workload Standards (Chart-per-Service)

## 1. Per-Service Chart Structure

Maintain an identical file layout across every service chart so engineers and CI pipelines can navigate any microservice predictably:

```text
charts/<service-name>/
├── Chart.yaml                  # Semantic chart version + pinned appVersion
├── values.yaml                 # Safe, environment-agnostic defaults
├── values-dev.yaml             # Minimal replicas, lower resource requests/limits
├── values-test.yaml            # Integration-ready sizing and test endpoints
├── values-prod.yaml            # HA replicas, PDBs, HPA, and zone topology spread
├── values.schema.json          # JSON Schema enforcing required values and types
└── templates/
    ├── _helpers.tpl            # Standard naming, selector, and label helpers
    ├── serviceaccount.yaml     # Workload Identity annotated ServiceAccount
    ├── deployment.yaml         # Workload spec with probes and securityContext
    ├── service.yaml            # ClusterIP service definition
    ├── pdb.yaml                # PodDisruptionBudget (enabled in prod)
    ├── hpa.yaml                # HorizontalPodAutoscaler (optional per service)
    └── secretprovider.yaml     # Azure Key Vault CSI or ExternalSecret mapping
```

## 2. Templating & Values Hygiene

- **Separate Image Repository and Tag:** Expose `image.repository`, `image.tag`, and `image.pullPolicy` independently in `values.yaml`. Do not hardcode `:latest` tags or registry URLs inside templates.
- **Environment Overrides Only:** Keep `values.yaml` free of environment-specific hostnames, replica counts, or Azure resource IDs; place those strictly in `values-dev.yaml`, `values-test.yaml`, and `values-prod.yaml`.
- **Standardized Helpers (`_helpers.tpl`):** Generate resource names (`fullname`), immutable `matchLabels`, and standard `app.kubernetes.io/*` metadata labels through `_helpers.tpl` rather than inline string interpolation.
- **Schema Validation:** Update `values.schema.json` whenever adding or renaming fields in `values.yaml` so invalid types or missing required inputs fail during `helm lint` rather than at cluster sync time.

## 3. AKS Workload Identity & Secrets

- **Federated Identity Binding:** Render a dedicated `ServiceAccount` per service annotated with `azure.workload.identity/client-id` and set the pod label `azure.workload.identity/use: "true"` when the workload accesses Azure PaaS resources.
- **Runtime Secret Injection:** Mount or sync secrets from Azure Key Vault via `SecretProviderClass` (Secrets Store CSI Driver) or `ExternalSecret` resources. Do not template plaintext or base64-encoded Kubernetes `Secret` manifests.

## 4. Production Resilience & Pod Security

- **Hardened Security Context:** Set `runAsNonRoot: true` and `seccompProfile.type: RuntimeDefault` at the pod level, and set `allowPrivilegeEscalation: false`, `readOnlyRootFilesystem: true` (where supported), and `capabilities.drop: ["ALL"]` on every container.
- **Resource Sizing & Health Probes:** Require explicit CPU and memory `requests` and `limits`, plus `readinessProbe` and `livenessProbe` definitions on every container.
- **Availability Controls:** Enable `PodDisruptionBudget` (`minAvailable` or `maxUnavailable`) and `topologySpreadConstraints` across availability zones in `values-prod.yaml`, paired with rolling update settings (`maxUnavailable: 0`) for zero-downtime deployments.

## 5. Validation Workflow

1. Run `helm lint charts/<service-name> -f charts/<service-name>/values-dev.yaml` (and `values-prod.yaml`) after any template or schema edit.
2. Render manifests locally with `helm template` to verify label selectors, annotations, and conditional blocks before committing.
