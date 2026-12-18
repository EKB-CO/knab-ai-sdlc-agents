---
description: 'Create, modify, or review native Terraform configurations on Azure using strict HCL coding standards.'
applyTo: '**/*.terraform,**/*.tf,**/*.tfvars,**/*.tflint.hcl,**/*.tf.json,**/*.tfvars.json'
---

# Azure Native Terraform Standards

## 1. Native-First Resource Strategy

- **Native Resources by Default:** Build infrastructure using native Terraform provider resources (`azurerm` first) unless explicitly instructed to use Azure Verified Modules (AVM) or an internal private module registry.
- **Provider Selection & Pinning:**
  - Pin latest stable Terraform and provider versions in `terraform.tf`.
  - Default to `azurerm`. Use `azapi` only for preview Azure features or properties missing from `azurerm`, and document the reason in an inline comment.
  - Use the `azdo` provider when provisioning Azure DevOps resources.
  - Do not introduce extra utility providers (`random`, `tls`, etc.) or external community modules without explicit user confirmation and a comment explaining why.
- **Local Module Extraction:** Keep resources flat and native within the service root module by default. Extract a reusable local module under `modules/<module_name>` only when an identical multi-resource pattern is repeated across services and the user agrees to the abstraction.

## 2. Repository & Folder Layout

Maintain a consistent root-module layout and use `.tfvars` files to isolate environment differences rather than duplicating folders, branches, or repositories per environment. Keep environments structurally identical while optimizing SKUs for non-production.

```text
terraform/
├── service_name/                   # Terraform root module (AZD compatible)
│   ├── terraform.tf                # Terraform & provider version constraints + backend
│   ├── main.tf                     # Core orchestration and cross-resource composition
│   ├── <resource_type>.tf          # Resource-grouped definitions (e.g., storage_account.tf)
│   ├── variables.tf                # Typed input variables grouped by resource
│   ├── locals.tf                   # Computed values, common tags, and for_each maps
│   ├── outputs.tf                  # Minimal outputs required by downstream consumers
│   └── environments/
│       ├── dev.tfvars
│       ├── test.tfvars
│       └── prod.tfvars
└── README.md                       # Keep updated with variables/outputs (terraform-docs compatible)
```

- Do not alter an established folder structure without explicit user confirmation.
- Use `snake_case` consistently for all files, variables, locals, resource labels, and module names.

## 3. Variables, Locals & Outputs

### Variables (`variables.tf`)
- Declare an explicit `type` and comprehensive `description` on every variable.
- Group related resource settings into structured object variables for readability:
  ```hcl
  variable "key_vault_settings" {
    description = "Configuration parameters for the Azure Key Vault instance."
    type = object({
      soft_delete_retention_days = number
      allowed_ip_ranges          = list(string)
    })
  }
  ```
- Avoid nullable defaults (`default = null`) for collection types (`list`, `map`, `set`) unless there is an explicit operational requirement.
- Mark sensitive inputs with `sensitive = true` and handle sensitive defaults safely; do not set `sensitive = false` explicitly.

### Locals (`locals.tf`)
- Place computed values, `common_tags`, and `for_each` source maps in `locals.tf` with clear, predictable types:
  ```hcl
  locals {
    common_tags = {
      Environment = var.environment
      Project     = var.project_name
      Owner       = var.owner
      CreatedBy   = "terraform"
    }

    project_functions = {
      "01" = {
        app_settings = {
          VAR_NAME = var.var_value
        }
      }
    }
  }
  ```

### Outputs (`outputs.tf`)
- Define outputs only when values must be consumed by another Terraform configuration or CI/CD stage.
- Include a clear `description` on every output and set `sensitive = true` whenever exposing sensitive attributes.

## 4. HCL Design & Coding Standards

- **Iteration (`for_each` over `count`):** Do not use `count`. Define single resources directly, and use `for_each` with string-keyed maps for multiple instances to maintain stable state addresses.
- **Implicit Dependencies:** Rely on direct attribute references between resources. Remove redundant `depends_on` arguments, and do not use `depends_on` on module outputs.
- **Dynamic Blocks & Fallbacks:** Use `dynamic` blocks for optional nested configurations, and use `coalesce()` or `try()` for safe default resolution.
- **Data Sources:** Acceptable in root modules for looking up existing landing-zone resources; avoid inside reusable local modules—pass explicit input variables instead.
- **Grab object keys for names:** If locals.tf has multiple map objects, use each.key for defining name resource, avoid extra logic for resource name definition

## 5. Secrets & State Management

- **Zero Stored Secrets:** Prefer Azure Managed Identities over passwords, access keys, or service principal secrets.
- **Ephemeral Secrets:** Use `ephemeral` resources and write-only arguments (Terraform v1.11+) whenever supported by the provider so sensitive values do not persist in Terraform state. Store unavoidable secrets in Azure Key Vault.
- **Remote State:** Configure an Azure Storage remote backend with state locking and encryption in transit and at rest.
- **Read-Only State & Cache:** Treat `**/*.tfstate` and `**/.terraform/**` strictly as read-only inspection targets. Never commit state files to source control.

## 6. Anti-Patterns to Avoid

- Hardcoding environment values, resource IDs, or `subscription_id` inside provider blocks (source `ARM_SUBSCRIPTION_ID` from environment variables).
- Using `local-exec` provisioners unless strictly unavoidable.
- Using `terraform import` as a regular delivery pattern or making manual portal changes to Terraform-managed resources.
- Writing deeply nested conditional expressions that obscure resource intent.

## 7. Validation & Execution Workflow

1. Inventory existing resources before refactoring and offer to remove unused resource blocks.
2. Format code with `terraform fmt` and run `terraform validate` to verify syntax.
3. Require explicit user confirmation before running `terraform plan`.
4. Never run `terraform apply` from local workstations or directly against production—test in non-production environments first and ensure idempotency.
