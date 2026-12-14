# MULTI-CLOUD-AGENTIC-DEVOPS

[![Infrastructure checks](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/actions/workflows/infrastructure.yml/badge.svg)](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/actions/workflows/infrastructure.yml)
[![Stage A checks](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/actions/workflows/stage-a.yml/badge.svg)](https://github.com/karitselmuthu/MULTI-CLOUD-AGENTIC-DEVOPS/actions/workflows/stage-a.yml)

Production-oriented Agentic DevOps platform for governed infrastructure and application delivery across AWS and GCP. <!-- Azure support is commented out and will be used in future. -->

## Current state

Stage A local foundation: validated requests, persistent workflow records, durable Temporal mock workflows, LangGraph planning, signed approval binding, and an OPA-gated mock tool gateway. Stage B adds locally validated AWS and GCP Terraform sandbox modules <!-- Azure module is commented out for future use -->, a prototype plan policy, and a mock delivery report. Stages C and D add local mock contracts for TACOS, workload identity, provenance, observability, resilience, ITSM, tenant policy, and a Backstage template. No cloud or external system mutation is implemented. [The roadmap status table](docs/roadmap/implementation-status.md) separates local evidence from live acceptance gates.

The new [knowledge, model gateway and dashboard slice](docs/architecture/knowledge-gateway-dashboard.md) adds Qdrant-filtered local reference retrieval, provider-neutral routing, separate artifact/cache adapters, optional Langfuse and OpenTelemetry observations, retrieval evaluation, and a [React dashboard](apps/dashboard/README.md). These remain local development integrations; the connected enterprise gates are documented in that architecture note.

The [repository integration review](docs/architecture/repository-integration-review.md) maps the newer domain directories to code and names the Backstage, pgvector and distributed-system gates that remain open.
The [private AWS platform sandbox](infrastructure/environments/aws-platform-sandbox/README.md) packages the mock API and worker for a guarded ECS Fargate pilot, and the [private GCP platform sandbox](infrastructure/environments/gcp-platform-sandbox/README.md) packages them for a guarded Cloud Run v2 pilot. Both start with zero worker/service tasks until a one-shot database migration succeeds and require pre-existing private networking, PostgreSQL, Temporal Cloud, TLS, and scoped cloud access. Neither makes the platform production ready.
The [frontend acceptance matrix](docs/roadmap/frontend-acceptance.md) tracks FE-01–FE-13 with local browser evidence and the remaining SSO, Backstage, accessibility and load gates.

The [M1–M6 acceptance contract](docs/roadmap/milestone-acceptance.md) maps each requested criterion to executable evidence and names the live gates that remain open.
The [test category matrix](docs/governance/test-matrix.md) tracks unit, integration, cloud, negative, recovery, security, supply chain, evaluation, performance, and disaster recovery coverage.

The repository follows the proposed domain layout. Directories without implemented workstreams contain `.gitkeep` placeholders so Git retains the full structure. The [cloud capability matrix](cloud/capability_matrix.yaml) records planned AWS and GCP mappings <!-- Azure mappings are commented out for future use -->; it does not imply active integrations.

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

<svg viewBox="0 0 960 560" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="platform-architecture-title platform-architecture-desc" id="platform-architecture-root">
        <title id="platform-architecture-title">Control plane and multi-cloud trust boundaries</title>
        <desc id="platform-architecture-desc">Architecture showing developer requests entering the FastAPI intake, flowing through Temporal and LangGraph planning to an OPA-gated execution boundary for GCP and AWS, while direct cloud bypasses are blocked and Azure remains deferred.</desc>
        <defs>
      <style>#platform-architecture-root { --color-paper:   #f5f5f5;
      --color-ink:     #2d3142;
      --color-muted:   #4f5d75;
      --color-accent:  #bf4520;
      --font-sans:     'Geist', system-ui, sans-serif;
      --font-serif:    'Instrument Serif', 'Noto Serif', 'Noto Serif KR', serif;
      --font-mono:     'Geist Mono', ui-monospace, monospace; }
      #platform-architecture-root { font-family: var(--font-sans); color: var(--color-ink); }
      #platform-architecture-root .diagram-container { width: 100%; overflow-x: auto; }
      @media print {
#platform-architecture-root .diagram-container { overflow-x: visible; }
}</style>
          <marker id="platform-architecture-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#4f5d75"/></marker>
          <marker id="platform-architecture-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#bf4520"/></marker>
          <marker id="platform-architecture-arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#2e5aa8"/></marker>
          <marker id="platform-architecture-stop-bar" markerWidth="8" markerHeight="10" refX="4" refY="5" orient="auto"><line x1="4" y1="1" x2="4" y2="9" stroke="#bf4520" stroke-width="2"/></marker>
        </defs>
        <rect width="100%" height="100%" fill="#f5f5f5"/>
        <!-- Zones (drawn first) -->
        <rect x="32" y="40" width="176" height="392" rx="8" fill="#2d3142" stroke="#2d3142" stroke-width="0.8" fill-opacity="0.02" stroke-opacity="0.12"/>
        <rect x="44" y="44" width="112" height="12" rx="2" fill="#f5f5f5"/>
        <text x="100" y="53" fill="#5a6580" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.14em">PORTAL &amp; INTAKE</text>
        <rect x="240" y="40" width="440" height="392" rx="8" fill="#2d3142" stroke="#2d3142" stroke-width="0.8" fill-opacity="0.02" stroke-opacity="0.12"/>
        <rect x="256" y="44" width="144" height="12" rx="2" fill="#f5f5f5"/>
        <text x="328" y="53" fill="#5a6580" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.14em">GOVERNED CONTROL PLANE</text>
        <rect x="712" y="40" width="216" height="392" rx="8" fill="#2d3142" stroke="#bf4520" stroke-width="1" stroke-dasharray="4,4" fill-opacity="0.02" stroke-opacity="0.35"/>
        <rect x="724" y="44" width="128" height="12" rx="2" fill="#f5f5f5"/>
        <text x="788" y="53" fill="#5a6580" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.14em">CLOUD BOUNDARY</text>
        <!-- Arrows (drawn before boxes) -->
        <!-- 1. Portal -> FastAPI API -->
        <line x1="192" y1="120" x2="264" y2="120" stroke="#2e5aa8" stroke-width="1.2" marker-end="url(#platform-architecture-arrow-link)"/>
        <!-- 2. FastAPI API -> Postgres & Temporal (fanned on bottom/right) -->
        <line x1="344" y1="156" x2="344" y2="216" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#platform-architecture-arrow)"/>
        <line x1="424" y1="120" x2="496" y2="120" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#platform-architecture-arrow)"/>
        <!-- 3. Temporal -> LangGraph Planner -->
        <line x1="576" y1="156" x2="576" y2="216" stroke="#bf4520" stroke-width="1.4" marker-end="url(#platform-architecture-arrow-accent)"/>
        <!-- 4. LangGraph Planner -> OPA Gateway -->
        <line x1="576" y1="288" x2="576" y2="336" stroke="#bf4520" stroke-width="1.4" marker-end="url(#platform-architecture-arrow-accent)"/>
        <!-- 5. OPA Gateway -> GCP Sandbox & AWS Sandbox (16px offset corridors: x=688 and x=704) -->
        <path d="M 656,356 H 680 Q 688,356 688,348 V 128 Q 688,120 696,120 H 736" fill="none" stroke="#bf4520" stroke-width="1.4" marker-end="url(#platform-architecture-arrow-accent)"/>
        <path d="M 656,376 H 696 Q 704,376 704,368 V 260 Q 704,252 712,252 H 736" fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#platform-architecture-arrow)"/>
        <!-- 6. Forbidden direct bypass from Portal toward Cloud Boundary (stops before boundary at x=708) -->
        <path d="M 120,156 V 456 Q 120,464 128,464 H 708" fill="none" stroke="#bf4520" stroke-width="1.2" stroke-dasharray="4,3" marker-end="url(#platform-architecture-stop-bar)"/>
        <!-- Arrow labels (opaque mask with 6-10px gap) -->
        <rect x="200" y="100" width="56" height="12" rx="2" fill="#f5f5f5"/>
        <text x="228" y="109" fill="#2e5aa8" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">HTTPS</text>
        <rect x="432" y="100" width="56" height="12" rx="2" fill="#f5f5f5"/>
        <text x="460" y="109" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">DISPATCH</text>
        <rect x="292" y="180" width="44" height="12" rx="2" fill="#f5f5f5"/>
        <text x="314" y="189" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">PERSIST</text>
        <rect x="584" y="180" width="52" height="12" rx="2" fill="#f5f5f5"/>
        <text x="610" y="189" fill="#bf4520" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">PLAN DAG</text>
        <rect x="584" y="306" width="60" height="12" rx="2" fill="#f5f5f5"/>
        <text x="614" y="315" fill="#bf4520" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">PLAN HASH</text>
        <rect x="336" y="444" width="112" height="12" rx="2" fill="#f5f5f5"/>
        <text x="392" y="453" fill="#bf4520" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">BYPASS BLOCKED</text>
        <!-- Node 1: Developer / Portal -->
        <rect x="48" y="84" width="144" height="72" rx="6" fill="#f5f5f5"/>
        <rect x="48" y="84" width="144" height="72" rx="6" fill="#4f5d75" stroke="#5a6580" stroke-width="1" fill-opacity="0.10"/>
        <rect x="56" y="92" width="32" height="12" rx="2" fill="none" stroke="#5a6580" stroke-width="0.8" stroke-opacity="0.40"/>
        <text x="72" y="101" fill="#5a6580" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">USER</text>
        <text x="120" y="124" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Dashboard &amp; CLI</text>
        <text x="120" y="140" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">React · Backstage</text>
        <!-- Node 2: FastAPI Intake -->
        <rect x="264" y="84" width="160" height="72" rx="6" fill="#f5f5f5"/>
        <rect x="264" y="84" width="160" height="72" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <rect x="272" y="92" width="28" height="12" rx="2" fill="none" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.40"/>
        <text x="286" y="101" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">API</text>
        <text x="344" y="124" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Control Plane API</text>
        <text x="344" y="140" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">FastAPI · :8000</text>
        <!-- Node 3: PostgreSQL -->
        <rect x="264" y="216" width="160" height="72" rx="6" fill="#f5f5f5"/>
        <rect x="264" y="216" width="160" height="72" rx="6" fill="#2d3142" stroke="#4f5d75" stroke-width="1" fill-opacity="0.05"/>
        <rect x="272" y="224" width="36" height="12" rx="2" fill="none" stroke="#4f5d75" stroke-width="0.8" stroke-opacity="0.45"/>
        <text x="290" y="233" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">STORE</text>
        <text x="344" y="256" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">PostgreSQL</text>
        <text x="344" y="272" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">workflows · audit</text>
        <!-- Node 4: Temporal Worker -->
        <rect x="496" y="84" width="160" height="72" rx="6" fill="#f5f5f5"/>
        <rect x="496" y="84" width="160" height="72" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <rect x="504" y="92" width="36" height="12" rx="2" fill="none" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.40"/>
        <text x="522" y="101" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">ORCH</text>
        <text x="576" y="124" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Temporal Worker</text>
        <text x="576" y="140" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">RequestWorkflow</text>
        <!-- Node 5: LangGraph Planner (Focal #1) -->
        <rect x="496" y="216" width="160" height="72" rx="6" fill="#f5f5f5"/>
        <rect x="496" y="216" width="160" height="72" rx="6" fill="#bf4520" stroke="#bf4520" stroke-width="1.2" fill-opacity="0.08"/>
        <rect x="504" y="224" width="40" height="12" rx="2" fill="none" stroke="#bf4520" stroke-width="0.8" stroke-opacity="0.50"/>
        <text x="524" y="233" fill="#bf4520" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">AGENT</text>
        <text x="576" y="256" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">LangGraph Planner</text>
        <text x="576" y="272" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">Qdrant · ModelRouter</text>
        <!-- Node 6: OPA Policy Gate (Focal #2) -->
        <rect x="496" y="336" width="160" height="72" rx="6" fill="#f5f5f5"/>
        <rect x="496" y="336" width="160" height="72" rx="6" fill="#bf4520" stroke="#bf4520" stroke-width="1.2" fill-opacity="0.08"/>
        <rect x="504" y="344" width="36" height="12" rx="2" fill="none" stroke="#bf4520" stroke-width="0.8" stroke-opacity="0.50"/>
        <text x="522" y="353" fill="#bf4520" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">GATE</text>
        <text x="576" y="376" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">OPA Policy Gate</text>
        <text x="576" y="392" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">HMAC · tools.rego</text>
        <!-- Node 7: GCP Sandbox -->
        <rect x="736" y="84" width="168" height="72" rx="6" fill="#f5f5f5"/>
        <rect x="736" y="84" width="168" height="72" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <rect x="744" y="92" width="32" height="12" rx="2" fill="none" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.40"/>
        <text x="760" y="101" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">GCP</text>
        <text x="820" y="124" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">GCP Sandbox</text>
        <text x="820" y="140" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">Cloud Run · GAR · VPC</text>
        <!-- Node 8: AWS Sandbox -->
        <rect x="736" y="216" width="168" height="72" rx="6" fill="#f5f5f5"/>
        <rect x="736" y="216" width="168" height="72" rx="6" fill="#2d3142" stroke="#2d3142" stroke-width="1" fill-opacity="0.03" stroke-opacity="0.30"/>
        <rect x="744" y="224" width="32" height="12" rx="2" fill="none" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.25"/>
        <text x="760" y="233" fill="#5a6580" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">AWS</text>
        <text x="820" y="256" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">AWS Sandbox</text>
        <text x="820" y="272" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">ECS · ECR · VPC</text>
        <!-- Node 9: Azure (Deferred / Future) -->
        <rect x="736" y="336" width="168" height="72" rx="6" fill="#f5f5f5"/>
        <rect x="736" y="336" width="168" height="72" rx="6" fill="#2d3142" stroke="#2d3142" stroke-width="1" stroke-dasharray="4,3" fill-opacity="0.02" stroke-opacity="0.20"/>
        <rect x="744" y="344" width="44" height="12" rx="2" fill="none" stroke="#5a6580" stroke-width="0.8" stroke-opacity="0.35"/>
        <text x="766" y="353" fill="#5a6580" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">FUTURE</text>
        <text x="820" y="376" fill="#4f5d75" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Azure (Deferred)</text>
        <text x="820" y="392" fill="#5a6580" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">commented for later</text>
        <!-- Legend strip -->
        <line x1="32" y1="496" x2="928" y2="496" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.12"/>
        <text x="32" y="516" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.18em">LEGEND</text>
        <rect x="32" y="528" width="14" height="10" rx="2" fill="#bf4520" stroke="#bf4520" stroke-width="1" fill-opacity="0.08"/>
        <text x="52" y="536" fill="#4f5d75" font-size="8.5" font-family="'Geist', system-ui, sans-serif">Privileged gate / agent</text>
        <rect x="200" y="528" width="14" height="10" rx="2" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <text x="220" y="536" fill="#4f5d75" font-size="8.5" font-family="'Geist', system-ui, sans-serif">Active service</text>
        <rect x="332" y="528" width="14" height="10" rx="2" fill="#2d3142" stroke="#2d3142" stroke-width="1" stroke-dasharray="3,2" fill-opacity="0.02" stroke-opacity="0.20"/>
        <text x="352" y="536" fill="#4f5d75" font-size="8.5" font-family="'Geist', system-ui, sans-serif">Deferred target (Azure)</text>
        <line x1="504" y1="533" x2="528" y2="533" stroke="#bf4520" stroke-width="1.4" marker-end="url(#platform-architecture-arrow-accent)"/>
        <text x="536" y="536" fill="#4f5d75" font-size="8.5" font-family="'Geist', system-ui, sans-serif">Approved paved road</text>
        <line x1="680" y1="533" x2="704" y2="533" stroke="#bf4520" stroke-width="1.2" stroke-dasharray="4,3"/>
        <text x="712" y="536" fill="#4f5d75" font-size="8.5" font-family="'Geist', system-ui, sans-serif">Blocked bypass</text>
      </svg>

### Governed request workflow lifecycle

<svg viewBox="0 0 960 520" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="workflow-lifecycle-title workflow-lifecycle-desc" id="workflow-lifecycle-root">
        <title id="workflow-lifecycle-title">Governed request workflow lifecycle</title>
        <desc id="workflow-lifecycle-desc">State lifecycle map showing primary phases from Received through Planning, Executing, Delivering, and Completed, with Awaiting Approval and Activity Retry in the wait/recovery band and Approval Expired or Plan Rejected as terminal outcomes.</desc>
        <defs>
      <style>#workflow-lifecycle-root { --color-paper:#f5f5f5; --color-ink:#2d3142; --color-muted:#4f5d75; --color-accent:#bf4520; --font-sans:'Geist',system-ui,sans-serif; --font-serif:'Instrument Serif','Noto Serif',serif; --font-mono:'Geist Mono',ui-monospace,monospace; }
      #workflow-lifecycle-root { font-family: var(--font-sans); color: var(--color-ink); }
      #workflow-lifecycle-root .diagram-container { width:100%; overflow-x:auto; }
      @media print {
#workflow-lifecycle-root .diagram-container { overflow-x: visible; }
}</style>
          <marker id="workflow-lifecycle-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#4f5d75"/></marker>
          <marker id="workflow-lifecycle-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#bf4520"/></marker>
        </defs>
        <rect width="100%" height="100%" fill="#f5f5f5"/>
        <!-- Band containers -->
        <rect x="24" y="36" width="912" height="124" rx="8" fill="#4f5d75" stroke="#2d3142" stroke-width="0.8" fill-opacity="0.035" stroke-opacity="0.12"/>
        <rect x="24" y="392" width="912" height="104" rx="8" fill="#2d3142" stroke="#2d3142" stroke-width="0.8" fill-opacity="0.035" stroke-opacity="0.12"/>
        <text x="40" y="56" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">WAIT / RECOVERY</text>
        <text x="40" y="200" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">PRIMARY PHASES</text>
        <text x="40" y="412" fill="#5a6580" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">TERMINAL OUTCOMES</text>
        <!-- Transitions drawn before state boxes -->
        <!-- Start -> Received -->
        <line x1="40" y1="252" x2="64" y2="252" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#workflow-lifecycle-arrow)"/>
        <!-- Received -> Planning -->
        <line x1="204" y1="252" x2="236" y2="252" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#workflow-lifecycle-arrow)"/>
        <!-- Planning -> Awaiting Approval -->
        <path d="M 308,216 V 184 Q 308,176 316,176 H 388 Q 396,176 396,168 V 140" fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#workflow-lifecycle-arrow)"/>
        <!-- Awaiting Approval -> Executing -->
        <path d="M 452,140 V 168 Q 452,176 460,176 H 492 Q 500,176 500,184 V 216" fill="none" stroke="#bf4520" stroke-width="1.4" marker-end="url(#workflow-lifecycle-arrow-accent)"/>
        <!-- Executing -> Delivering -->
        <line x1="572" y1="252" x2="604" y2="252" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#workflow-lifecycle-arrow)"/>
        <!-- Delivering -> Completed -->
        <line x1="744" y1="252" x2="788" y2="252" stroke="#bf4520" stroke-width="1.4" marker-end="url(#workflow-lifecycle-arrow-accent)"/>
        <!-- Executing -> Activity Retry -->
        <path d="M 524,216 V 176 Q 524,168 532,168 H 644 Q 652,168 652,160 V 140" fill="none" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4" marker-end="url(#workflow-lifecycle-arrow)"/>
        <!-- Activity Retry -> Delivering -->
        <path d="M 676,140 V 216" fill="none" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4" marker-end="url(#workflow-lifecycle-arrow)"/>
        <!-- Planning -> Plan Rejected -->
        <path d="M 308,288 V 412" fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#workflow-lifecycle-arrow)"/>
        <!-- Awaiting Approval -> Approval Expired -->
        <path d="M 424,140 V 412" fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#workflow-lifecycle-arrow)"/>
        <!-- Transition label masks (opaque paper fill, 6-10px gap) -->
        <g font-family="'Geist Mono', ui-monospace, monospace" font-size="7.5" text-anchor="middle" letter-spacing="0.06em" fill="#4f5d75">
          <rect x="206" y="232" width="28" height="12" rx="2" fill="#f5f5f5"/><text x="220" y="241">POLL</text>
          <rect x="316" y="158" width="52" height="12" rx="2" fill="#f5f5f5"/><text x="342" y="167">PLANNED</text>
          <rect x="460" y="158" width="52" height="12" rx="2" fill="#f5f5f5"/><text x="486" y="167" fill="#bf4520">APPROVE</text>
          <rect x="572" y="232" width="32" height="12" rx="2" fill="#f5f5f5"/><text x="588" y="241">NEXT</text>
          <rect x="748" y="232" width="36" height="12" rx="2" fill="#f5f5f5"/><text x="766" y="241" fill="#bf4520">PASS</text>
          <rect x="576" y="150" width="44" height="12" rx="2" fill="#f5f5f5"/><text x="598" y="159">ERROR</text>
          <rect x="684" y="172" width="44" height="12" rx="2" fill="#f5f5f5"/><text x="706" y="181">RETRY</text>
          <rect x="252" y="344" width="48" height="12" rx="2" fill="#f5f5f5"/><text x="276" y="353">DENIED</text>
          <rect x="432" y="344" width="52" height="12" rx="2" fill="#f5f5f5"/><text x="458" y="353">24H EXP</text>
        </g>
        <!-- Start dot -->
        <circle cx="34" cy="252" r="6" fill="#2d3142"/>
        <!-- Primary Rail: 5 ordered states -->
        <rect x="64" y="216" width="140" height="72" rx="8" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <text x="134" y="248" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Received</text>
        <text x="134" y="266" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">postgres row</text>
        <rect x="236" y="216" width="140" height="72" rx="8" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <text x="306" y="248" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Planning</text>
        <text x="306" y="266" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">langgraph · sha256</text>
        <rect x="432" y="216" width="140" height="72" rx="8" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <text x="502" y="248" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Executing</text>
        <text x="502" y="266" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">opa mock.execute</text>
        <rect x="604" y="216" width="140" height="72" rx="8" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <text x="674" y="248" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Delivering</text>
        <text x="674" y="266" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">scan · attest · gitops</text>
        <rect x="788" y="216" width="140" height="72" rx="8" fill="#bf4520" stroke="#bf4520" stroke-width="1.2" fill-opacity="0.08"/>
        <circle cx="810" cy="238" r="7" fill="none" stroke="#bf4520" stroke-width="1"/>
        <circle cx="810" cy="238" r="4" fill="#bf4520"/>
        <text x="858" y="248" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Completed</text>
        <text x="858" y="266" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">report persisted</text>
        <!-- Wait / Recovery states -->
        <rect x="352" y="68" width="144" height="72" rx="8" fill="#f5f5f5" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4"/>
        <rect x="360" y="76" width="36" height="12" rx="2" fill="none" stroke="#4f5d75" stroke-width="0.8" stroke-opacity="0.45"/>
        <text x="378" y="85" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">WAIT</text>
        <text x="424" y="108" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Awaiting Approval</text>
        <text x="424" y="124" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">signal · 24h ttl</text>
        <rect x="596" y="68" width="144" height="72" rx="8" fill="#f5f5f5" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4"/>
        <rect x="604" y="76" width="52" height="12" rx="2" fill="none" stroke="#4f5d75" stroke-width="0.8" stroke-opacity="0.45"/>
        <text x="630" y="85" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">RECOVERY</text>
        <text x="668" y="108" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Activity Retry</text>
        <text x="668" y="124" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">temporal max 3</text>
        <!-- Terminal Outcomes -->
        <rect x="236" y="412" width="144" height="72" rx="8" fill="#2d3142" stroke="#4f5d75" stroke-width="1" fill-opacity="0.04"/>
        <rect x="244" y="420" width="56" height="12" rx="2" fill="none" stroke="#4f5d75" stroke-width="0.8" stroke-opacity="0.45"/>
        <text x="272" y="429" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">TERMINAL</text>
        <text x="308" y="452" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Plan Rejected</text>
        <text x="308" y="468" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">policy / module</text>
        <rect x="404" y="412" width="144" height="72" rx="8" fill="#2d3142" stroke="#4f5d75" stroke-width="1.4" stroke-dasharray="3,3" fill-opacity="0.04"/>
        <rect x="412" y="420" width="56" height="12" rx="2" fill="none" stroke="#4f5d75" stroke-width="0.8" stroke-opacity="0.45"/>
        <text x="440" y="429" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">TERMINAL</text>
        <text x="476" y="452" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Approval Expired</text>
        <text x="476" y="468" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">timeout reached</text>
      </svg>

### End-to-end governed delivery sequence

<svg viewBox="0 0 960 600" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="request-sequence-title request-sequence-desc" id="request-sequence-root">
        <title id="request-sequence-title">End-to-end governed delivery sequence</title>
        <desc id="request-sequence-desc">Sequence diagram tracing a request from Requester through Control Plane API, Temporal Worker, OPA/Approver verification, and Delivery Simulation with an alt branch for valid versus rejected approval.</desc>
        <defs>
      <style>#request-sequence-root { --color-paper:#f5f5f5; --color-ink:#2d3142; --color-muted:#4f5d75; --color-accent:#bf4520; --font-sans:'Geist',system-ui,sans-serif; --font-serif:'Instrument Serif','Noto Serif',serif; --font-mono:'Geist Mono',ui-monospace,monospace; }
      #request-sequence-root { font-family: var(--font-sans); color: var(--color-ink); }
      #request-sequence-root .diagram-container { width:100%; overflow-x:auto; }
      @media print {
#request-sequence-root .diagram-container { overflow-x: visible; }
}</style>
          <marker id="request-sequence-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#4f5d75"/></marker>
          <marker id="request-sequence-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#bf4520"/></marker>
          <marker id="request-sequence-arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#2e5aa8"/></marker>
          <marker id="request-sequence-arrow-open" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polyline points="0 0, 8 3, 0 6" fill="none" stroke="#4f5d75" stroke-width="1.2"/></marker>
        </defs>
        <rect width="100%" height="100%" fill="#f5f5f5"/>
        <!-- Lifelines at x = 104, 300, 496, 692, 864 -->
        <line x1="104" y1="104" x2="104" y2="516" stroke="#2d3142" stroke-width="1" stroke-dasharray="3,3" stroke-opacity="0.22"/>
        <line x1="300" y1="104" x2="300" y2="516" stroke="#2d3142" stroke-width="1" stroke-dasharray="3,3" stroke-opacity="0.22"/>
        <line x1="496" y1="104" x2="496" y2="516" stroke="#2d3142" stroke-width="1" stroke-dasharray="3,3" stroke-opacity="0.22"/>
        <line x1="692" y1="104" x2="692" y2="516" stroke="#2d3142" stroke-width="1" stroke-dasharray="3,3" stroke-opacity="0.22"/>
        <line x1="864" y1="104" x2="864" y2="516" stroke="#2d3142" stroke-width="1" stroke-dasharray="3,3" stroke-opacity="0.22"/>
        <!-- Combined Fragment: ALT for approval decision -->
        <rect x="80" y="264" width="808" height="236" rx="4" fill="#2d3142" stroke="#2d3142" stroke-width="1" fill-opacity="0.02" stroke-opacity="0.22"/>
        <rect x="80" y="264" width="40" height="16" rx="2" fill="#f5f5f5" stroke="#2d3142" stroke-width="1" stroke-opacity="0.22"/>
        <text x="100" y="276" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.12em">ALT</text>
        <text x="132" y="280" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.04em">[signed approval matches plan_digest]</text>
        <line x1="88" y1="436" x2="880" y2="436" stroke="#2d3142" stroke-width="1" stroke-dasharray="4,3" stroke-opacity="0.20"/>
        <text x="132" y="452" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.04em">[else: invalid token or 24h timeout]</text>
        <!-- Activation bars -->
        <rect x="296" y="132" width="8" height="48" fill="#2d3142" stroke="#4f5d75" stroke-width="0.8" fill-opacity="0.06"/>
        <rect x="492" y="196" width="8" height="48" fill="#2d3142" stroke="#4f5d75" stroke-width="0.8" fill-opacity="0.06"/>
        <rect x="296" y="304" width="8" height="40" fill="#2d3142" stroke="#4f5d75" stroke-width="0.8" fill-opacity="0.06"/>
        <rect x="688" y="328" width="8" height="40" fill="#2d3142" stroke="#4f5d75" stroke-width="0.8" fill-opacity="0.06"/>
        <rect x="860" y="368" width="8" height="44" fill="#2d3142" stroke="#4f5d75" stroke-width="0.8" fill-opacity="0.06"/>
        <!-- Message arrows (top -> down) -->
        <!-- M1: Requester -> API -->
        <line x1="104" y1="136" x2="296" y2="136" stroke="#2e5aa8" stroke-width="1.2" marker-end="url(#request-sequence-arrow-link)"/>
        <!-- M2: API -> Requester (202) -->
        <line x1="296" y1="176" x2="104" y2="176" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4" marker-end="url(#request-sequence-arrow)"/>
        <!-- M3: API -> Worker (async dispatch) -->
        <line x1="304" y1="200" x2="492" y2="200" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4" marker-end="url(#request-sequence-arrow-open)"/>
        <!-- M4: Worker self-plan -->
        <path d="M 500,212 H 532 V 236 H 500" fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#request-sequence-arrow)"/>
        <!-- M5: Requester -> API (POST /approve) -->
        <line x1="104" y1="308" x2="296" y2="308" stroke="#2e5aa8" stroke-width="1.2" marker-end="url(#request-sequence-arrow-link)"/>
        <!-- M6: API -> OPA/Approver (signal + verify) -->
        <line x1="304" y1="332" x2="688" y2="332" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#request-sequence-arrow)"/>
        <!-- M7: OPA -> Delivery Sim (mock.execute) -->
        <line x1="696" y1="372" x2="860" y2="372" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#request-sequence-arrow)"/>
        <!-- M8: Delivery Sim -> Requester (headline success) -->
        <line x1="860" y1="408" x2="104" y2="408" stroke="#bf4520" stroke-width="1.4" marker-end="url(#request-sequence-arrow-accent)"/>
        <!-- M9: Else branch API -> Requester (403 / expired) -->
        <line x1="296" y1="480" x2="104" y2="480" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4" marker-end="url(#request-sequence-arrow)"/>
        <!-- Message label masks (6-10px above stroke) -->
        <g font-family="'Geist Mono', ui-monospace, monospace" font-size="8" text-anchor="middle" letter-spacing="0.06em">
          <rect x="148" y="116" width="104" height="12" rx="2" fill="#f5f5f5"/><text x="200" y="125" fill="#2e5aa8">POST /REQUESTS</text>
          <rect x="156" y="156" width="88" height="12" rx="2" fill="#f5f5f5"/><text x="200" y="165" fill="#4f5d75">202 RECEIVED</text>
          <rect x="352" y="180" width="92" height="12" rx="2" fill="#f5f5f5"/><text x="398" y="189" fill="#4f5d75">POLL QUEUED</text>
          <rect x="540" y="218" width="96" height="12" rx="2" fill="#f5f5f5"/><text x="588" y="227" fill="#4f5d75">LANGGRAPH</text>
          <rect x="148" y="288" width="104" height="12" rx="2" fill="#f5f5f5"/><text x="200" y="297" fill="#2e5aa8">POST /APPROVE</text>
          <rect x="404" y="312" width="112" height="12" rx="2" fill="#f5f5f5"/><text x="460" y="321" fill="#4f5d75">OPA GATE CHECK</text>
          <rect x="728" y="352" width="100" height="12" rx="2" fill="#f5f5f5"/><text x="778" y="361" fill="#4f5d75">DELIVER PLAN</text>
          <rect x="392" y="388" width="128" height="12" rx="2" fill="#f5f5f5"/><text x="456" y="397" fill="#bf4520">DELIVERY REPORT</text>
          <rect x="148" y="460" width="104" height="12" rx="2" fill="#f5f5f5"/><text x="200" y="469" fill="#4f5d75">403 / EXPIRED</text>
        </g>
        <!-- Actor boxes (top) -->
        <rect x="36" y="40" width="136" height="64" rx="6" fill="#4f5d75" stroke="#5a6580" stroke-width="1" fill-opacity="0.10"/>
        <text x="104" y="68" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Requester</text>
        <text x="104" y="84" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">UI / CLI / Approver</text>
        <rect x="232" y="40" width="136" height="64" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <text x="300" y="68" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Control API</text>
        <text x="300" y="84" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">FastAPI · DB</text>
        <rect x="428" y="40" width="136" height="64" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <text x="496" y="68" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Temporal Worker</text>
        <text x="496" y="84" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">RequestWorkflow</text>
        <rect x="624" y="40" width="136" height="64" rx="6" fill="#bf4520" stroke="#bf4520" stroke-width="1.2" fill-opacity="0.08"/>
        <text x="692" y="68" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">OPA Gate</text>
        <text x="692" y="84" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">HMAC · Policy</text>
        <rect x="796" y="40" width="136" height="64" rx="6" fill="#2d3142" stroke="#4f5d75" stroke-width="1" fill-opacity="0.05"/>
        <text x="864" y="68" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Delivery Sim</text>
        <text x="864" y="84" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">GCP / AWS target</text>
        <!-- Legend strip -->
        <line x1="36" y1="532" x2="928" y2="532" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.12"/>
        <text x="36" y="552" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.18em">LEGEND</text>
        <line x1="36" y1="570" x2="64" y2="570" stroke="#2e5aa8" stroke-width="1.2" marker-end="url(#request-sequence-arrow-link)"/>
        <text x="72" y="573" fill="#4f5d75" font-size="8.5" font-family="'Geist', system-ui, sans-serif">HTTP call</text>
        <line x1="168" y1="570" x2="196" y2="570" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4" marker-end="url(#request-sequence-arrow-open)"/>
        <text x="204" y="573" fill="#4f5d75" font-size="8.5" font-family="'Geist', system-ui, sans-serif">Async dispatch</text>
        <line x1="324" y1="570" x2="352" y2="570" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4" marker-end="url(#request-sequence-arrow)"/>
        <text x="360" y="573" fill="#4f5d75" font-size="8.5" font-family="'Geist', system-ui, sans-serif">Return</text>
        <line x1="440" y1="570" x2="468" y2="570" stroke="#bf4520" stroke-width="1.4" marker-end="url(#request-sequence-arrow-accent)"/>
        <text x="476" y="573" fill="#4f5d75" font-size="8.5" font-family="'Geist', system-ui, sans-serif">Headline delivery</text>
      </svg>

Additional component diagrams are embedded directly in [knowledge, model gateway and dashboard](docs/architecture/knowledge-gateway-dashboard.md), [Stage B infrastructure](docs/roadmap/stage-b-infrastructure.md), [security policy reference](docs/governance/security-policy-reference.md), [Week 1 specification](docs/roadmap/week-01-spec.md), and [local workflow recovery](docs/runbooks/local-workflow-recovery.md).
