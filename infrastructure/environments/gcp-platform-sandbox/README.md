# Private GCP platform sandbox

This root prepares an **internal** Cloud Run v2 deployment of the existing mock control plane. The API image includes the built React dashboard at `/` and the `opa` binary. It creates an internal Cloud Run service (`google_cloud_run_v2_service`) for the FastAPI API and dashboard, a Cloud Run worker pool (`google_cloud_run_v2_worker_pool`) for the Temporal worker, a one-shot Cloud Run migration job (`google_cloud_run_v2_job`), dedicated service accounts, and scoped IAM bindings for Secret Manager and Artifact Registry. The worker starts at zero instances and the API scales from zero until the database migration succeeds. It does **not** provision applications requested through the API, expose the dashboard publicly, or turn mock approvals into production approvals.

## Required inputs

Supply these from an approved GCP sandbox project before planning:

- A scoped operator identity (`gcloud auth application-default login` or Workload Identity Federation) for `gcp_project_id` and an access-controlled, versioned GCS state bucket with a dedicated prefix. Use a separate prefix from `../gcp-sandbox`.
- Enabled APIs in the project: `run.googleapis.com`, `secretmanager.googleapis.com`, `artifactregistry.googleapis.com`, `compute.googleapis.com`, and `iam.googleapis.com`.
- A VPC network and a private subnetwork in `gcp_region` with `private_ip_google_access = true` and Cloud NAT (or Private Service Connect) for outbound access to Temporal Cloud, Artifact Registry, and Secret Manager.
- Private PostgreSQL (for example Cloud SQL for PostgreSQL with private IP) with backups and a `postgresql+psycopg://...` URL stored as a Secret Manager secret (`database_url_secret_id`). The URL must use TLS as required by the database configuration.
- A Temporal Cloud namespace endpoint and API key, stored in Secret Manager (`temporal_api_key_secret_id`). Both API and worker use TLS. Confirm outbound TCP 7233 and namespace permissions.
- Separate Secret Manager secrets for a randomly generated dashboard bearer token (`dashboard_token_secret_id`) and agent signing key (`signing_key_secret_id`). Never put secret values in Terraform variables, state, Git, or container environment literals. The sandbox operator email is `dashboard_requester`.
- A digest-pinned Artifact Registry image built from the repository root (`REGION-docker.pkg.dev/PROJECT/REPO/IMAGE@sha256:DIGEST`). The repository may come from `../gcp-sandbox`.

The `api` and `worker` service accounts only receive `roles/secretmanager.secretAccessor` on the four named secrets and `roles/artifactregistry.reader` on the named repository. The `migration` service account only receives `roles/secretmanager.secretAccessor` on `database_url_secret_id` and `roles/artifactregistry.reader`.

## Build and review

Run the repository checks and build the image on a machine with Docker:

```sh
uv sync --locked --extra test
uv run --locked --extra test pytest -q tests
opa test security/opa infrastructure/policies -v
terraform fmt -check -recursive infrastructure
docker build --platform linux/amd64 -t REGION-docker.pkg.dev/PROJECT/REPO/devops-platform:COMMIT_SHA .
docker run --rm -e AWS_SANDBOX_MODE=0 -e GCP_SANDBOX_MODE=0 --entrypoint python REGION-docker.pkg.dev/PROJECT/REPO/devops-platform:COMMIT_SHA -c 'import apps.api.main; import orchestration.temporal.workers.mock_worker'
docker run --rm --entrypoint opa REGION-docker.pkg.dev/PROJECT/REPO/devops-platform:COMMIT_SHA version
```

Push the commit-tagged image to Artifact Registry and record its `sha256` digest:

```sh
gcloud auth configure-docker REGION-docker.pkg.dev
docker push REGION-docker.pkg.dev/PROJECT/REPO/devops-platform:COMMIT_SHA
```

Set `TF_VAR_image_uri` to `REGION-docker.pkg.dev/PROJECT/REPO/devops-platform@sha256:DIGEST`. Do not deploy a mutable tag.

Keep `api_min_instances=0` and `worker_instance_count=0`. Initialize this root with its own GCS prefix:

```sh
cd infrastructure/environments/gcp-platform-sandbox
terraform init -reconfigure \
  -backend-config="bucket=APPROVED_STATE_BUCKET" \
  -backend-config="prefix=gcp-platform-sandbox"
terraform validate
terraform plan -out=platform.tfplan
terraform show -json platform.tfplan > platform-plan.json
```

## Start in stages

1. Apply the reviewed plan with `api_min_instances=0` and `worker_instance_count=0`.
2. Execute the migration job once: `gcloud run jobs execute NAME-migration --region REGION --project PROJECT_ID --wait`. Confirm exit code **0** and inspect Cloud Logging before scaling the worker.
3. Plan and review a second change with `api_min_instances=1` and `worker_instance_count=1` (and `ingress="INGRESS_TRAFFIC_INTERNAL_LOAD_BALANCER"` if routing through an internal Application Load Balancer), then apply that saved plan.
4. From the approved private network (or via authenticated `roles/run.invoker`), call `/health` and require HTTP 200. Open `/` and enter the configured dashboard token. Call `/dashboard/workflows` without a bearer token and require 403.
5. Submit one GCP sandbox request (`cloud="gcp"`, `region="us-central1"`, `module="sandbox-api"`) and confirm it reaches `awaiting_approval`. This deployment deliberately disables the workstation mock approval issuer (`LOCAL_MOCK_APPROVAL_ENABLED=0`).

## Rollback and operations

For a bad rollout, restore the previous digest-pinned `image_uri` through a reviewed plan or route traffic back to the prior Cloud Run revision. For an incident, set `worker_instance_count=0` and `api_min_instances=0` through a reviewed plan. Rotate Secret Manager values and deploy a new revision so Cloud Run picks up updated `latest` secret versions.

This root is a private **mock pilot**. Public access, enterprise SSO, tenant authorization, a real approval issuer, saved-plan binding for application provisioning, live delivery adapters, managed alert destinations, and tested restore remain release gates.
