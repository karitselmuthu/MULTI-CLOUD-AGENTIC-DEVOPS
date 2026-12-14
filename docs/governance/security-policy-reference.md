# Security policy reference (local draft)

The mock tool gateway denies by default. The planning agent can read the catalog for its workflow; the DevOps agent can call `mock.execute` only with a matching workflow and valid plan-bound approval outside production. The sandbox Terraform plan policy blocks missing approval, digest mismatch, deletes, unapproved resources, public AWS subnets, GCP auto-created subnetworks or mutable Artifact Registry repositories, <!-- public Azure registries (commented out for future Azure support), --> and missing required tags or labels.

These rules are executable in `security/opa/tools.rego` and `infrastructure/policies/sandbox_plan.rego`. They are local prototypes; there is no cloud executor or organization-approved policy bundle connected yet.

## Defense-in-depth governance & policy stack

![Defense-in-depth governance and policy stack](../diagrams/governance-control-stack.svg)
