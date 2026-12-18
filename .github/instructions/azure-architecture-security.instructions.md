---
description: 'Enforce Azure architecture, networking, identity, security, and cost governance across IaC definitions.'
applyTo: '**/*.tf,**/*.tfvars,**/*.bicep,**/*.bicepparam'
---

# Azure Architecture, Identity & Security Standards

## 1. Resource Naming & Tagging

- **CAF Naming Conventions:** Follow [Microsoft Cloud Adoption Framework (CAF) naming standards](https://learn.microsoft.com/en-us/azure/cloud-adoption-framework/ready/azure-best-practices/resource-naming) using lowercase alphanumeric characters and hyphens where permitted (e.g., `<prefix>-<workload>-<env>-<region>-<instance>`).
- **Multi-Region Consistency:** Standardize region abbreviations across all environments and variables (e.g., `weu` for West Europe, `eus` for East US).
- **Mandatory Tagging:** Apply a baseline tag map (`Environment`, `Project`, `Owner`, `ManagedBy`) to every taggable Azure resource and resource group.

## 2. Resource Group Strategy

- **Existing Landing Zones:** Reuse existing resource groups whenever deploying into a pre-provisioned subscription or platform-managed boundary.
- **New Resource Groups:** Provision a new resource group only when workload lifecycle isolation requires it and after confirming with the user. Name it clearly after the workload, purpose, and environment (`rg-<workload>-<env>-<region>`).

## 3. Networking & Connectivity

- **Hub & Spoke Integration:** Validate existing VNet, subnet, and peering IDs before creating new virtual networks or address spaces. Avoid overlapping CIDRs across spokes or hybrid VPN/ExpressRoute connections.
- **Network Segmentation:** Attach Network Security Groups (NSGs) to every workload subnet and use Application Security Groups (ASGs) to group VMs or interfaces by tier rather than hardcoding IP ranges.
- **Private Endpoints optional:** When deploying PAAS services always ask user wheter he want to expose it via private endpoint (Key Vault, Storage Accounts, Azure SQL/PostgreSQL, Service Bus, Container Registry) integratd with private DNS zone
- **Public Access Exceptions:** If a public endpoint is strictly unavoidable, lock down access using explicit resource firewall rules or IP allowlists and document the justification in an inline comment.

## 4. Identity, Secrets & Compliance

- **Managed Identities and Service Principals:**
  - Ask user for  **User-Assigned** or **System-Assigned Managed Identities** for all Azure-to-Azure service authentication (AKS Workload Identity, Container Apps, App Service, Functions).
  - Do not create Entra ID Service Principals with client secrets or certificates unless integrating with an external legacy system that lacks Managed Identity support.
- **CI/CD Workload Federation:** Authenticate GitHub Actions and Azure DevOps pipelines using **OIDC Workload Identity Federation** rather than stored credentials.
- **Key Vault RBAC Model:** Configure Azure Key Vault with **Azure RBAC authorization** (`enable_rbac_authorization = true` / `enableRbacAuthorization: true`) instead of legacy vault access policies. Assign least-privilege data-plane roles (`Key Vault Secrets User` for workloads, `Key Vault Secrets Officer` for operators).
- **Least-Privilege RBAC:** Scope role assignments to the narrowest resource or resource group level. Do not assign subscription-wide `Owner` or `Contributor` roles to application identities.
- **Diagnostic Settings & Auditing:** Enable diagnostic settings on critical infrastructure (Key Vault, NSGs/Firewalls, AKS, databases, messaging) to stream audit logs and metrics to a centralized Log Analytics workspace.

## 5. Cost Management & Environment Sizing

- **Environment-Appropriate SKUs:** Optimize tier selection by environment—use cost-effective SKUs (e.g., Burstable, Basic, or single-zone Standard) for `dev` and `test`, and reserve high-availability, zone-redundant, or Premium SKUs for `prod`.
- **High-Cost Resource Gate:** Ask for explicit budget confirmation before adding high-cost infrastructure such as Azure Firewall, NAT Gateways, VPN/ExpressRoute Gateways, Premium App Service Plans, or large AKS node pools.
- **Clarify Constraints:** If SLA, traffic volume, or cost constraints are unspecified, ask before locking in a SKU tier.
