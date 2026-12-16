# MULTI-CLOUD-AGENTIC-DEVOPS
**Languages:** [![Python 69.2%](https://img.shields.io/badge/Python-69.2%25-3776AB?style=flat-square)](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/languages) [![HCL 14.2%](https://img.shields.io/badge/HCL-14.2%25-623CE4?style=flat-square)](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/languages) [![TypeScript 9.6%](https://img.shields.io/badge/TypeScript-9.6%25-3178C6?style=flat-square)](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/languages) [![Open Policy Agent 3.7%](https://img.shields.io/badge/Open%20Policy%20Agent-3.7%25-7D00FF?style=flat-square)](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/languages) [![CSS 2.8%](https://img.shields.io/badge/CSS-2.8%25-663399?style=flat-square)](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/languages) [![Dockerfile 0.5%](https://img.shields.io/badge/Dockerfile-0.5%25-2496ED?style=flat-square)](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/languages) [![HTML 0.1%](https://img.shields.io/badge/HTML-0.1%25-E34F26?style=flat-square)](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/languages)

[![Infrastructure checks](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/actions/workflows/infrastructure.yml/badge.svg)](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/actions/workflows/infrastructure.yml)
[![Stage A checks](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/actions/workflows/stage-a.yml/badge.svg)](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/actions/workflows/stage-a.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

![Python 69.1%](https://img.shields.io/badge/Python-69.1%25-3776AB?logo=python&logoColor=white)
![HCL 14.2%](https://img.shields.io/badge/HCL-14.2%25-844FBA?logo=terraform&logoColor=white)
![TypeScript 9.6%](https://img.shields.io/badge/TypeScript-9.6%25-3178C6?logo=typescript&logoColor=white)
![Open Policy Agent 3.7%](https://img.shields.io/badge/Open%20Policy%20Agent-3.7%25-5E7F?logo=openpolicyagent&logoColor=white)
![CSS 2.8%](https://img.shields.io/badge/CSS-2.8%25-663399)
![Dockerfile 0.5%](https://img.shields.io/badge/Dockerfile-0.5%25-2496ED?logo=docker&logoColor=white)
![HTML 0.1%](https://img.shields.io/badge/HTML-0.1%25-E34F26?logo=html5&logoColor=white)

Production-oriented Agentic DevOps platform for governed infrastructure and application delivery across AWS and GCP. <!-- Azure support is commented out and will be used in future. -->

## Current state

Local-first control plane for governed infrastructure across AWS and GCP (`both` supported; Azure commented out for future use). Defaults to local simulation (`EXECUTION_MODE=mock`); `EXECUTION_MODE=live` runs OPA-gated, plan-hash-bound Terraform provisioning (including shared EKS/GKE clusters, persistent registries, and ephemeral EOD-teardown namespaces).

- **Core & Governance:** FastAPI intake, PostgreSQL metadata, Temporal workflows (with EOD TTL teardown), LangGraph planning, signed approvals, and OPA policies ([roadmap status](docs/roadmap/implementation-status.md), [M1–M6 contract](docs/roadmap/milestone-acceptance.md)).
- **Cloud Sandboxes:** AWS (EKS, RDS, ECS Fargate) and GCP (GKE Autopilot, Cloud SQL, Cloud Run v2) Terraform stacks ([AWS platform](infrastructure/environments/aws-platform-sandbox/README.md), [GCP platform](infrastructure/environments/gcp-platform-sandbox/README.md), [capability matrix](cloud/capability_matrix.yaml)).
- **AI & Dashboard:** Qdrant retrieval, provider-neutral model routing, OTel/Langfuse adapters, and React UI ([architecture note](docs/architecture/knowledge-gateway-dashboard.md), [dashboard guide](apps/dashboard/README.md), [frontend acceptance](docs/roadmap/frontend-acceptance.md)).
- **Gates & Testing:** Remaining live enterprise gates and test coverage live in the [integration review](docs/architecture/repository-integration-review.md) and [test matrix](docs/governance/test-matrix.md).

## Local setup

Requires Python 3.11+, Docker and a local PostgreSQL service.

```sh
docker compose up -d postgres
uv venv
uv pip install -e '.[test]'
.venv/bin/python -m apps.api.init_db
.venv/bin/uvicorn apps.api.main:app --reload
```

Example request:

```sh
curl -X POST http://localhost:8000/requests \
  -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: demo-001' \
  -d '{"cloud":"aws","environment":"sandbox","requester":"engineer@example.com","application":{"name":"sample-api","repository":"https://github.com/example/sample-api"},"infrastructure":{"region":"us-east-1","module":"sandbox-api"},"approval":{"required":true}}'
```

Run tests with `.venv/bin/pytest`. See [Week 1 specification](docs/roadmap/week-01-spec.md) and [ADR 0001](docs/adr/0001-persistent-intake-before-orchestration.md).

For local development, start a Temporal dev server on `localhost:7233`, set `TEMPORAL_ADDRESS=localhost:7233` for the API, then run `.venv/bin/python -m orchestration.temporal.workers.mock_worker` in a separate terminal. The worker polls `received` rows and starts mock workflows. See [Week 2 specification](docs/roadmap/week-02-spec.md) and [ADR 0002](docs/adr/0002-temporal-dispatch-and-mock-boundary.md).

The planning activity uses an offline LangGraph graph and a mock module catalog. Golden requests and expected plan fields live under `evaluations/`. See [Week 3 specification](docs/roadmap/week-03-spec.md) and [ADR 0003](docs/adr/0003-langgraph-inside-planning-activity.md).

For mock approvals, run `uv run --locked python -m apps.cli.local_env` once to create a private, ignored `.env`, then source it in both API and worker terminals. Install the [OPA CLI](https://www.openpolicyagent.org/docs) and restart both processes. The dashboard can display a short-lived, plan-bound mock token for either AWS or GCP <!-- Azure is commented out for future use --> when `LOCAL_MOCK_APPROVAL_ENABLED=1`; this does not authenticate an approver. Full local steps are in the [dashboard guide](apps/dashboard/README.md). See [Week 4 specification](docs/roadmap/week-04-spec.md) and [Stage A verification](docs/roadmap/stage-a-verification.md).

After a mock workflow completes, `GET /workflows/{id}/report` returns branch, pull request, CI, security, and deployment simulation evidence. See [Stage B infrastructure](docs/roadmap/stage-b-infrastructure.md) and [Stage B delivery](docs/roadmap/stage-b-delivery.md). The Terraform modules and Helm chart are validated locally only; the plan policy is not connected to a real executor.

## Architecture & workflow diagrams

### Control plane & multi-cloud trust boundaries

![Control plane and multi-cloud trust boundaries](docs/diagrams/platform-architecture.svg)

### Governed request workflow lifecycle

![Governed request workflow lifecycle](docs/diagrams/workflow-lifecycle.svg)

### End-to-end governed delivery sequence

![End-to-end governed delivery sequence](docs/diagrams/request-sequence.svg)

Additional component diagrams are in [knowledge, model gateway and dashboard](docs/architecture/knowledge-gateway-dashboard.md), [Stage B infrastructure](docs/roadmap/stage-b-infrastructure.md), [security policy reference](docs/governance/security-policy-reference.md), [Week 1 specification](docs/roadmap/week-01-spec.md), and [local workflow recovery](docs/runbooks/local-workflow-recovery.md).
