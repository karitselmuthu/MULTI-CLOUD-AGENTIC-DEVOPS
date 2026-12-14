# GCP sandbox root

This root connects the approved GCP module to one explicitly selected GCP project. It creates only a custom-mode VPC network, a private subnetwork with Private Google Access enabled, and a Docker Artifact Registry repository with immutable tags. It does not deploy an application, GKE cluster, or Cloud Run service. Review the proposed subnet CIDR against existing VPC networks before any live plan.

The Google provider pins operations to `gcp_project_id`. Terraform state should use an existing, access-controlled GCS bucket with object versioning enabled; this repository does not create that bucket. Never put service account key JSON files in Terraform files or `-backend-config`; use short-lived ADC (`gcloud auth application-default login`) or Workload Identity Federation. [GCS backend](https://developer.hashicorp.com/terraform/language/backend/gcs).

Once the project owner supplies the project ID, region, zone, state bucket, prefix, and subnet CIDR, run the read-only preflight from the repository root:

```sh
uv run --locked python -m apps.cli.gcp_preflight \
  --project-id APPROVED_PROJECT_ID \
  --region REGION --zone APPROVED_ZONE \
  --subnet-cidr APPROVED_SUBNET_CIDR
```

Initialize state with the approved GCS bucket:

```sh
cd infrastructure/environments/gcp-sandbox
export TF_VAR_gcp_project_id=APPROVED_PROJECT_ID
export TF_VAR_gcp_region=REGION
export TF_VAR_name=UNIQUE_SANDBOX_PREFIX
export TF_VAR_subnet_cidr=APPROVED_SUBNET_CIDR
export TF_VAR_owner=OWNER_LABEL
export TF_VAR_cost_center=COST_CENTER_LABEL

terraform init -reconfigure \
  -backend-config="bucket=EXISTING_STATE_BUCKET" \
  -backend-config="prefix=gcp-sandbox"
```

The first connected step is a **saved plan and policy review**, not an apply. The current dashboard approval token is bound to the **mock** plan digest, so it cannot authorize a real Terraform plan.
