# Knowledge, model gateway and dashboard slice

The implementation keeps four kinds of data separate:

| Data | Owner | Current adapter |
| --- | --- | --- |
| Workflow request, status and audit metadata | PostgreSQL | SQLAlchemy records |
| Immutable plan and evidence artifacts | Object store | `data/object_storage/` MinIO/S3-compatible adapter; local file adapter for tests |
| Approved reference text and search vectors | Qdrant | `knowledge/` pipeline with local in-memory tests and optional authenticated service |
| Disposable context cache | Redis | `data/redis/` optional tenant-prefixed TTL adapter |

### Four-store data separation & retention

<svg viewBox="0 0 960 440" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="data-separation-layers-title data-separation-layers-desc" id="data-separation-layers-root">
        <title id="data-separation-layers-title">Four-store data separation and retention</title>
        <desc id="data-separation-layers-desc">Layer stack separating durable PostgreSQL workflow metadata, focal immutable object-store evidence, Qdrant tenant-filtered vectors, and disposable Redis TTL cache.</desc>
        <defs>
      <style>#data-separation-layers-root { --color-paper:#f5f5f5; --color-ink:#2d3142; --color-muted:#4f5d75; --color-accent:#bf4520; --font-sans:'Geist',system-ui,sans-serif; --font-serif:'Instrument Serif','Noto Serif',serif; --font-mono:'Geist Mono',ui-monospace,monospace; }
      #data-separation-layers-root { font-family: var(--font-sans); color: var(--color-ink); }
      #data-separation-layers-root .diagram-container { width:100%; overflow-x:auto; }
      @media print {
#data-separation-layers-root .diagram-container { overflow-x: visible; }
}</style></defs>
        <rect width="100%" height="100%" fill="#f5f5f5"/>
        <!-- Direction column -->
        <text x="64" y="68" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.16em">DURABLE</text>
        <line x1="64" y1="84" x2="64" y2="336" stroke="#2d3142" stroke-width="1" stroke-opacity="0.30"/>
        <polygon points="60,84 68,84 64,76" fill="#4f5d75"/>
        <text x="64" y="352" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.16em">EPHEMERAL</text>
        <!-- Outer hairlines -->
        <line x1="120" y1="80" x2="920" y2="80" stroke="#2d3142" stroke-width="1" stroke-opacity="0.12"/>
        <line x1="120" y1="336" x2="920" y2="336" stroke="#2d3142" stroke-width="1" stroke-opacity="0.12"/>
        <!-- L4: Workflow Metadata (PostgreSQL) -->
        <rect x="120" y="80" width="800" height="64" fill="#ffffff"/>
        <line x1="120" y1="144" x2="920" y2="144" stroke="#2d3142" stroke-width="1" stroke-opacity="0.12"/>
        <text x="140" y="116" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">L4</text>
        <text x="232" y="118" fill="#2d3142" font-size="14" font-weight="600" font-family="'Geist', system-ui, sans-serif">Workflow Metadata</text>
        <text x="900" y="116" fill="#4f5d75" font-size="10" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">PostgreSQL · workflows + audit_events</text>
        <!-- L3: Immutable Evidence (FOCAL) -->
        <rect x="120" y="144" width="800" height="64" fill="#bf4520" fill-opacity="0.08"/>
        <rect x="120" y="144" width="800" height="64" fill="none" stroke="#bf4520" stroke-width="1"/>
        <text x="140" y="180" fill="#bf4520" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" font-weight="600" letter-spacing="0.14em">L3</text>
        <text x="232" y="182" fill="#2d3142" font-size="14" font-weight="600" font-family="'Geist', system-ui, sans-serif">Immutable Evidence</text>
        <text x="900" y="180" fill="#bf4520" font-size="10" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">Object Store (GCS / S3 / MinIO) · sha256 artifacts</text>
        <!-- L2: Approved Vectors -->
        <rect x="120" y="208" width="800" height="64" fill="#f5f5f5"/>
        <line x1="120" y1="272" x2="920" y2="272" stroke="#2d3142" stroke-width="1" stroke-opacity="0.12"/>
        <text x="140" y="244" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">L2</text>
        <text x="232" y="246" fill="#2d3142" font-size="14" font-weight="600" font-family="'Geist', system-ui, sans-serif">Approved Knowledge</text>
        <text x="900" y="244" fill="#4f5d75" font-size="10" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">Qdrant · tenant + role ACL filter</text>
        <!-- L1: Disposable Cache -->
        <rect x="120" y="272" width="800" height="64" fill="#ececec"/>
        <text x="140" y="308" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">L1</text>
        <text x="232" y="310" fill="#2d3142" font-size="14" font-weight="600" font-family="'Geist', system-ui, sans-serif">Disposable Cache</text>
        <text x="900" y="308" fill="#4f5d75" font-size="10" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">Redis · tenant TTL only (never approvals)</text>
        <!-- Caption -->
        <text x="120" y="392" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.16em">BOUNDARY RULE</text>
        <text x="240" y="392" fill="#4f5d75" font-size="9" font-family="'Geist', system-ui, sans-serif" font-style="italic">Approvals and plan digests never enter Redis or Qdrant; immutable artifacts stay isolated in object storage.</text>
      </svg>

### Grounded knowledge retrieval & model routing flow

<svg viewBox="0 0 728 356" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="knowledge-llm-flow-title knowledge-llm-flow-desc" id="knowledge-llm-flow-root">
        <title id="knowledge-llm-flow-title">Grounded knowledge retrieval and model routing</title>
        <desc id="knowledge-llm-flow-desc">Role-scoped data flow from Curator markdown ingestion and embedding through Planner tenant-filtered Qdrant retrieval and Model Router quota selection to Gateway structured plan hashing.</desc>
        <defs>
      <style>#knowledge-llm-flow-root { --paper: #f5f5f5; --paper-2: #ececec; --ink: #2d3142; --muted: #4f5d75;
      --soft: #5a6580; --rule: rgba(45,49,66,0.12); --accent: #bf4520;
      --accent-tint: rgba(191,69,32,0.08); --link: #2e5aa8;
      --sans: 'Geist', system-ui, sans-serif; --serif: 'Instrument Serif', 'Noto Serif', serif;
      --mono: 'Geist Mono', ui-monospace, monospace; }
      #knowledge-llm-flow-root { color: var(--ink); font-family: var(--sans); }
      #knowledge-llm-flow-root .diagram-container { width: 100%; overflow-x: auto; }
      #knowledge-llm-flow-root .step-number, #knowledge-llm-flow-root .step-label, #knowledge-llm-flow-root .lane-label, #knowledge-llm-flow-root .role-text, #knowledge-llm-flow-root .chip-text, #knowledge-llm-flow-root .legend-label { font-family: var(--mono); text-anchor: middle; }
      #knowledge-llm-flow-root .step-number { fill: var(--ink); font-size: 7px; font-weight: 600; }
      #knowledge-llm-flow-root .step-label { fill: var(--muted); font-size: 7px; font-weight: 500; letter-spacing: 0.12em; }
      #knowledge-llm-flow-root .lane-label { fill: var(--muted); font-size: 8px; font-weight: 500; letter-spacing: 0.14em; }
      #knowledge-llm-flow-root .role-text { fill: var(--ink); font-size: 6px; font-weight: 600; }
      #knowledge-llm-flow-root .node-title { fill: var(--ink); font: 600 9px var(--sans); text-anchor: middle; }
      #knowledge-llm-flow-root .node-sub { fill: var(--muted); font: 400 6.5px var(--mono); text-anchor: middle; }
      #knowledge-llm-flow-root .node-tool { fill: var(--soft); font: 400 6.5px var(--mono); text-anchor: middle; }
      #knowledge-llm-flow-root .chip-text { fill: #fff; font-size: 5px; font-weight: 700; }
      #knowledge-llm-flow-root .focal-text { fill: var(--accent); }
      #knowledge-llm-flow-root .legend-label { fill: var(--muted); font-size: 7px; font-weight: 500; letter-spacing: 0.12em; text-anchor: end; }
      #knowledge-llm-flow-root .legend-text { fill: var(--muted); font: 400 7px var(--sans); }
      @media print {
#knowledge-llm-flow-root .diagram-container { overflow-x: visible; }
}</style>
          <marker id="knowledge-llm-flow-arr-muted" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6 Z" fill="#4f5d75"/></marker>
          <marker id="knowledge-llm-flow-arr-accent" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6 Z" fill="#bf4520"/></marker>
          <marker id="knowledge-llm-flow-arr-link" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6 Z" fill="#2e5aa8"/></marker>
        </defs>
        <rect width="728" height="356" fill="#f5f5f5"/>
        <rect x="0" y="36" width="728" height="80" fill="#2d3142" fill-opacity="0.018"/>
        <rect x="0" y="196" width="728" height="80" fill="#2d3142" fill-opacity="0.018"/>
        <!-- Header and lane dividers -->
        <line x1="0" y1="36" x2="728" y2="36" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.12"/>
        <line x1="0" y1="116" x2="728" y2="116" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.12"/>
        <line x1="0" y1="196" x2="728" y2="196" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.12"/>
        <line x1="0" y1="276" x2="728" y2="276" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.12"/>
        <line x1="140" y1="36" x2="140" y2="276" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.12"/>
        <g aria-label="Pipeline steps">
          <rect x="180" y="6" width="32" height="16" rx="8" fill="#2d3142" fill-opacity="0.12"/><text x="196" y="14" class="step-number">01</text><text x="196" y="29" class="step-label">INGEST</text>
          <rect x="292" y="6" width="32" height="16" rx="8" fill="#2d3142" fill-opacity="0.12"/><text x="308" y="14" class="step-number">02</text><text x="308" y="29" class="step-label">INDEX</text>
          <rect x="404" y="6" width="32" height="16" rx="8" fill="#bf4520" fill-opacity="0.20"/><text x="420" y="14" class="step-number focal-text">03</text><text x="420" y="29" class="step-label focal-text">RETRIEVE</text>
          <rect x="516" y="6" width="32" height="16" rx="8" fill="#2d3142" fill-opacity="0.12"/><text x="532" y="14" class="step-number">04</text><text x="532" y="29" class="step-label">ROUTE</text>
          <rect x="628" y="6" width="32" height="16" rx="8" fill="#2d3142" fill-opacity="0.12"/><text x="644" y="14" class="step-number">05</text><text x="644" y="29" class="step-label">PROPOSE</text>
        </g>
        <g aria-label="Role lanes">
          <text x="70" y="72" class="lane-label">KNOWLEDGE</text><text x="70" y="84" class="lane-label">CURATOR</text>
          <text x="70" y="152" class="lane-label">PLANNER</text><text x="70" y="164" class="lane-label">AGENT</text>
          <text x="70" y="232" class="lane-label">MODEL</text><text x="70" y="244" class="lane-label">GATEWAY</text>
        </g>
        <!-- Connectors first -->
        <path d="M 246,76 H 258" fill="none" stroke="#4f5d75" marker-end="url(#knowledge-llm-flow-arr-muted)"/>
        <path d="M 358,76 H 412 Q 420,76 420,84 V 124" fill="none" stroke="#bf4520" stroke-width="1.2" marker-end="url(#knowledge-llm-flow-arr-accent)"/>
        <path d="M 470,156 H 482" fill="none" stroke="#4f5d75" marker-end="url(#knowledge-llm-flow-arr-muted)"/>
        <path d="M 582,156 H 636 Q 644,156 644,164 V 204" fill="none" stroke="#2e5aa8" marker-end="url(#knowledge-llm-flow-arr-link)"/>
        <rect x="364" y="56" width="56" height="12" rx="2" fill="#f5f5f5"/>
        <text x="392" y="65" fill="#bf4520" font-size="7.5" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.06em">ACL EXCERPT</text>
        <!-- Node 1: Allowlist Docs -->
        <rect x="146" y="44" width="100" height="64" rx="6" fill="#f5f5f5" stroke="#2d3142" stroke-opacity="0.25"/>
        <rect x="150" y="48" width="18" height="10" rx="3" fill="#2d3142" fill-opacity="0.12"/><text x="159" y="55" class="role-text">CUR</text>
        <text x="196" y="67" class="node-title">Allowlist Docs</text><text x="196" y="79" class="node-sub">repo:// markdown</text><text x="196" y="91" class="node-tool">RepositoryIngestor</text>
        <rect x="150" y="98" width="16" height="8" rx="3" fill="#9c6b50"/><text x="158" y="104" class="chip-text">FL</text>
        <rect x="226" y="98" width="16" height="8" rx="3" fill="#5e7a9b"/><text x="234" y="104" class="chip-text">DB</text>
        <!-- Node 2: Chunk & Embed -->
        <rect x="258" y="44" width="100" height="64" rx="6" fill="#f5f5f5" stroke="#2d3142" stroke-opacity="0.25"/>
        <rect x="262" y="48" width="18" height="10" rx="3" fill="#2d3142" fill-opacity="0.12"/><text x="271" y="55" class="role-text">CUR</text>
        <text x="308" y="67" class="node-title">Chunk &amp; Embed</text><text x="308" y="79" class="node-sub">128d token vectors</text><text x="308" y="91" class="node-tool">Qdrant upserts</text>
        <rect x="262" y="98" width="16" height="8" rx="3" fill="#5e7a9b"/><text x="270" y="104" class="chip-text">DB</text>
        <rect x="338" y="98" width="16" height="8" rx="3" fill="#5e7a9b"/><text x="346" y="104" class="chip-text">DB</text>
        <!-- Node 3: Qdrant Search (focal) -->
        <rect x="370" y="124" width="100" height="64" rx="6" fill="#bf4520" stroke="#bf4520" stroke-width="1.2" fill-opacity="0.07"/>
        <rect x="374" y="128" width="18" height="10" rx="3" fill="#bf4520" fill-opacity="0.20"/><text x="383" y="135" class="role-text focal-text">PLN</text>
        <text x="420" y="147" class="node-title">Qdrant Search</text><text x="420" y="159" class="node-sub">tenant + role ACL</text><text x="420" y="171" class="node-tool">source@revision</text>
        <rect x="374" y="178" width="16" height="8" rx="3" fill="#5e7a9b"/><text x="382" y="184" class="chip-text">DB</text>
        <rect x="450" y="178" width="16" height="8" rx="3" fill="#b8915a"/><text x="458" y="184" class="chip-text">TB</text>
        <!-- Node 4: Model Router -->
        <rect x="482" y="124" width="100" height="64" rx="6" fill="#f5f5f5" stroke="#2d3142" stroke-opacity="0.25"/>
        <rect x="486" y="128" width="18" height="10" rx="3" fill="#2d3142" fill-opacity="0.12"/><text x="495" y="135" class="role-text">PLN</text>
        <text x="532" y="147" class="node-title">Model Router</text><text x="532" y="159" class="node-sub">residency · quota</text><text x="532" y="171" class="node-tool">RoutedGateway</text>
        <rect x="486" y="178" width="16" height="8" rx="3" fill="#b8915a"/><text x="494" y="184" class="chip-text">TB</text>
        <rect x="562" y="178" width="16" height="8" rx="3" fill="#b8915a"/><text x="570" y="184" class="chip-text">TB</text>
        <!-- Node 5: Plan Proposal -->
        <rect x="594" y="204" width="100" height="64" rx="6" fill="#f5f5f5" stroke="#2d3142" stroke-opacity="0.25"/>
        <rect x="598" y="208" width="18" height="10" rx="3" fill="#2d3142" fill-opacity="0.12"/><text x="607" y="215" class="role-text">GTW</text>
        <text x="644" y="227" class="node-title">Plan Proposal</text><text x="644" y="239" class="node-sub">validated · sha256</text><text x="644" y="251" class="node-tool">OTel · Langfuse</text>
        <rect x="598" y="258" width="16" height="8" rx="3" fill="#b8915a"/><text x="606" y="264" class="chip-text">TB</text>
        <rect x="674" y="258" width="16" height="8" rx="3" fill="#9c6b50"/><text x="682" y="264" class="chip-text">FL</text>
        <!-- Legend: steps -->
        <text x="164" y="293" class="legend-label">STEPS</text>
        <rect x="180" y="284" width="24" height="12" rx="6" fill="#2d3142" fill-opacity="0.12"/><text x="192" y="292" class="step-number">01</text><text x="212" y="293" class="legend-text">Ingest</text>
        <rect x="272" y="284" width="24" height="12" rx="6" fill="#2d3142" fill-opacity="0.12"/><text x="284" y="292" class="step-number">02</text><text x="304" y="293" class="legend-text">Index</text>
        <rect x="360" y="284" width="24" height="12" rx="6" fill="#bf4520" fill-opacity="0.20"/><text x="372" y="292" class="step-number focal-text">03</text><text x="392" y="293" class="legend-text">Retrieve</text>
        <rect x="468" y="284" width="24" height="12" rx="6" fill="#2d3142" fill-opacity="0.12"/><text x="480" y="292" class="step-number">04</text><text x="500" y="293" class="legend-text">Route</text>
        <rect x="568" y="284" width="24" height="12" rx="6" fill="#2d3142" fill-opacity="0.12"/><text x="580" y="292" class="step-number">05</text><text x="600" y="293" class="legend-text">Propose</text>
        <!-- Legend: data types -->
        <text x="164" y="314" class="legend-label">DATA TYPE</text>
        <rect x="180" y="306" width="16" height="8" rx="3" fill="#5e7a9b"/><text x="188" y="312" class="chip-text">DB</text><text x="202" y="314" class="legend-text">Vectors / Chunks</text>
        <rect x="292" y="306" width="16" height="8" rx="3" fill="#b8915a"/><text x="300" y="312" class="chip-text">TB</text><text x="314" y="314" class="legend-text">Structured</text>
        <rect x="380" y="306" width="16" height="8" rx="3" fill="#9c6b50"/><text x="388" y="312" class="chip-text">FL</text><text x="402" y="314" class="legend-text">Doc / Artifact</text>
        <text x="480" y="314" class="legend-text">left chip = input · right chip = output</text>
        <!-- Legend: flow -->
        <text x="164" y="336" class="legend-label">FLOW</text>
        <line x1="180" y1="333" x2="204" y2="333" stroke="#4f5d75" marker-end="url(#knowledge-llm-flow-arr-muted)"/><text x="212" y="336" class="legend-text">Standard handoff</text>
        <line x1="324" y1="333" x2="348" y2="333" stroke="#bf4520" stroke-width="1.2" marker-end="url(#knowledge-llm-flow-arr-accent)"/><text x="356" y="336" class="legend-text">Focal handoff</text>
        <line x1="460" y1="333" x2="484" y2="333" stroke="#2e5aa8" marker-end="url(#knowledge-llm-flow-arr-link)"/><text x="492" y="336" class="legend-text">Validated plan</text>
      </svg>

No long-lived agent memory is persisted in this slice. The optional Redis cache is disposable and cannot hold workflow approvals or durable state. If memory is added later, it needs its own tenant-scoped contract and retention policy separate from Qdrant documents and PostgreSQL workflows.

The local knowledge agent returns excerpts and `source@revision` references. The `knowledge/` pipeline separates allowlisted ingestion, Markdown chunking, embeddings, tenant/role access filters, Qdrant retrieval, reranking and citations. The planner passes retrieved excerpts through the model gateway and includes source revisions in the plan digest. A changed source revision therefore requires a new plan approval. The seed script indexes five **local fixtures** covering Terraform modules, cloud standards, security policy and a recovery runbook; `approved_by=local-fixture-only` is not a verified enterprise approval. Only an authorized document publishing service should call `KnowledgeIndex.approve` in a connected deployment.

The offline vectorizer is a deterministic 128-dimensional token hash. It makes repeatable local tests possible, but it is not a semantic embedding model and has no production retrieval-quality claim. The retrieval evaluation records recall, precision and reciprocal rank separately from existing planner, security and workflow-reliability tests. The Qdrant query applies tenant and role filters before ranking; remote Qdrant requires an API key and HTTPS except on loopback. The Qdrant service in Docker Compose binds only to loopback and uses a development key.

The model router accepts provider profiles for reasoning, estimated latency, estimated cost and allowed residency. It fails closed if no provider qualifies. Both registered local providers currently use the same offline mock implementation; no external model call or real cost measurement occurs. `HTTPModelProvider` can call a separately operated HTTPS model service with a structured JSON contract; provider capabilities and residency are operator-supplied metadata and must be validated in a connected deployment. Agents use the gateway contract and do not import provider SDKs. `TracedModelGateway` can create an OpenTelemetry span and a Langfuse generation observation when the optional observability dependencies and Langfuse credentials are configured. It sends only routing metadata, not request text or retrieved documents. API detail and worker planning spans use a workflow-derived trace ID for local correlation. A connected OTLP exporter and standard distributed context propagation are still needed for production trace continuity.

The model service contract is `POST {"request": <RequestCreate>, "context": [{"source", "revision", "excerpt"}]}` with bearer authentication and a response of `{"proposal": <PlanProposal>}`. The planner validates the response against `PlanProposal` and rejects any changed cloud, environment or application. A service that receives retrieved excerpts must treat them as untrusted data, even when the document has publishing metadata.

The React dashboard uses token-gated local API endpoints to submit requests and show workflow detail. It limits history to one configured requester. It does not provide enterprise SSO, authenticated approver identity, a live cloud inventory or production deployment history. The existing request and approval endpoints remain local-development interfaces and must be protected before external access.

## Run local Qdrant fixtures

```sh
export QDRANT_API_KEY="$(openssl rand -hex 24)"
docker compose --profile knowledge up -d qdrant
export QDRANT_URL=http://127.0.0.1:6333
export KNOWLEDGE_TENANT=local-team
export KNOWLEDGE_ROLES=planner
uv run --locked python -m agents.knowledge.seed_local
```

Use the same `QDRANT_URL`, `QDRANT_API_KEY`, `KNOWLEDGE_TENANT` and `KNOWLEDGE_ROLES` in the worker process. The worker's configured tenant and roles are a local fixture; connected deployments must derive these from authenticated workload identity rather than environment variables.

## Source references

- [Qdrant local search and filtered query](https://qdrant.tech/documentation/quickstart/)
- [Qdrant authentication and network controls](https://qdrant.tech/documentation/security/)
- [Langfuse Python observation API](https://langfuse.com/docs/observability/sdk/instrumentation)
- [OpenTelemetry Python instrumentation](https://opentelemetry.io/docs/languages/python/instrumentation/)
- [React effects for external data](https://react.dev/reference/react/useEffect)
- [Vite development proxy](https://vite.dev/config/server-options#server-proxy)
- [MinIO Python object API](https://docs.min.io/aistor/developers/sdk/python/api/)
- [Redis Python client](https://redis.io/docs/latest/develop/clients/redis-py/)
