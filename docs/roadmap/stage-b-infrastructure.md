# Stage B infrastructure slice (weeks 5–6)

Status: locally validated module scaffold; no cloud resources created.

The AWS and GCP modules each define one isolated network, one private subnet, and one container registry. <!-- Azure module is commented out for future Azure support. --> Their outputs use common names (`network_id`, `private_subnet_id`, `registry_url`). Input tags/labels require `owner`, `cost_center`, and `environment=sandbox`. The AWS repository uses immutable tags and scan-on-push; the GCP module configures `auto_create_subnetworks = false`, `private_ip_google_access = true`, and Artifact Registry `immutable_tags = true`.

The sandbox plan policy at `infrastructure/policies/sandbox_plan.rego` is deny by default. It accepts the approved AWS and GCP resource types (`azurerm_*` types and rules are commented out for future use), sandbox environment, a matching SHA-256 approval digest, required tags/labels, and no delete or unapproved public/mutable configuration. This policy is currently a **local prototype** tested against synthetic Terraform JSON. Its `approval.valid` field is test data, not a trusted verification result. It must be integrated with a real plan producer and the signed approval service before a Terraform executor can trust it. In particular, a plan must be hashed from the exact binary plan that will be applied, and the executor must reject a changed plan after approval.

The AWS sandbox root and GCP sandbox root each provide explicit account/project guards, region, module inputs, and remote backend configuration (`s3` for AWS, `gcs` for GCP). See the [AWS sandbox root guide](../../infrastructure/environments/aws-sandbox/README.md), [state bucket bootstrap](../../infrastructure/environments/aws-state-bootstrap/README.md), and [GCP sandbox root guide](../../infrastructure/environments/gcp-sandbox/README.md). <!-- Azure root remains a future connected step. -->

Verification completed locally with Terraform 1.15.6, AWS provider 6.72.0, AzureRM provider 5.13.0, and OPA 1.22.2:

```text
terraform fmt -check -recursive infrastructure          PASS
terraform validate -no-color (AWS module)                PASS
terraform validate -no-color (Azure module)              PASS
opa test infrastructure/policies -v                      10/10 PASS
```

Terraform validation checks configuration syntax and provider schemas, not cloud behavior or a real plan. References: [Terraform validate](https://developer.hashicorp.com/terraform/cli/commands/validate), [module structure](https://developer.hashicorp.com/terraform/language/modules/develop/structure), [plan JSON](https://developer.hashicorp.com/terraform/internals/json-format), [OPA policy language](https://www.openpolicyagent.org/docs/policy-language).

## Private sandbox deployment topology (GCP & AWS)

![Private sandbox topology across GCP and AWS](../diagrams/sandbox-deployment.svg)
