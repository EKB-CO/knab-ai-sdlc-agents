---
description: 'Create, modify, or review Argo CD Applications, ApplicationSets, AppProjects, and GitOps sync configurations.'
applyTo: '**/argocd/**/*.yaml,**/argocd/**/*.yml,**/kustomize/**,**/manifests/**/*.yaml,**/manifests/**/*.yml'
---

# Argo CD & GitOps Delivery Standards

## 1. GitOps Repository Structure

- **Declarative Source of Truth:** Manage all cluster add-ons and workload deployments declaratively through Git. Do not rely on manual `kubectl apply` or `helm install` commands to patch drift.
- **Environment Promotion via Overrides:** Reference a single service Helm chart or Kustomize base paired with environment-specific value files (`values-dev.yaml`, `values-test.yaml`, `values-prod.yaml`) rather than maintaining separate environment branches.
- **Bootstrap Pattern:** Organize root orchestration using `ApplicationSet` generators (Git directory or matrix generators) or a clean App-of-Apps hierarchy separating platform infrastructure add-ons from application workloads.

## 2. Argo CD Application & Project Standards

- **AppProject Isolation:** Assign applications to dedicated `AppProject` resources with explicit `sourceRepos`, `destinations` (cluster and namespace), and `clusterResourceWhitelist` boundaries rather than defaulting to the unrestricted `default` project.
- **Immutable Revisions & Image Tags:**
  - Pin explicit chart versions or Git tags/commits for `targetRevision` in production.
  - Avoid `:latest` container image tags; reference immutable digests or semantic version tags updated through CI.
- **Recommended Sync Options:**
  - Enable `ServerSideApply=true` for operators and large CRDs (such as Prometheus, External Secrets Operator, or Cert-Manager).
  - Use `PruneLast=true` and `ApplyOutOfSyncOnly=true` to minimize unnecessary API churn and prevent premature resource deletion during rollouts.

## 3. Sync Policies & Production Guardrails

- **Environment Sync Strategy:**
  - **Non-Production (`dev`, `test`):** `automated` sync with `selfHeal: true` and `prune: true` is permitted for continuous integration feedback.
  - **Production (`prod`):** Require manual sync promotion after PR review (or gated CI approval) and disable unattended `prune: true` on stateful workloads, PVCs, and namespaces.
- **CLI Execution Boundaries:**
  - Read-only inspection commands (`argocd app get`, `argocd app diff`, `kustomize build`) are permitted.
  - Require explicit user confirmation before executing mutating commands (`argocd app sync`, `argocd app rollback`, `argocd app delete`, or `kubectl apply`).

## 4. Secrets & AKS Workload Identity Integration

- **Zero Secrets in Git:** Do not commit plaintext or base64-encoded Kubernetes `Secret` manifests to source control.
- **Azure Key Vault Injection:** Retrieve secrets at runtime from Azure Key Vault using the **Secrets Store CSI Driver (Azure Key Vault Provider)** or **External Secrets Operator (ESO)** authenticated via **AKS Workload Identity** (User-Assigned Managed Identity).
