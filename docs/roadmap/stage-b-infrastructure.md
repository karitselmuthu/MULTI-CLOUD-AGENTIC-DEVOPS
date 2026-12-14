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

<svg viewBox="0 0 960 440" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="sandbox-deployment-title sandbox-deployment-desc" id="sandbox-deployment-root">
        <title id="sandbox-deployment-title">Private sandbox topology across GCP and AWS</title>
        <desc id="sandbox-deployment-desc">Deployment topology across Operator VPN ingress, Private Sandbox runtime running API and Worker containers, and State and Registry services including focal Private Postgres, Temporal Cloud, and Artifact Registry.</desc>
        <defs>
      <style>#sandbox-deployment-root { --color-paper:#f5f5f5; --color-ink:#2d3142; --color-muted:#4f5d75; --color-accent:#bf4520; --font-sans:'Geist',system-ui,sans-serif; --font-serif:'Instrument Serif','Noto Serif',serif; --font-mono:'Geist Mono',ui-monospace,monospace; }
      #sandbox-deployment-root { font-family: var(--font-sans); color: var(--color-ink); }
      #sandbox-deployment-root .diagram-container { width:100%; overflow-x:auto; }
      @media print {
#sandbox-deployment-root .diagram-container { overflow-x: visible; }
}</style>
          <marker id="sandbox-deployment-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#4f5d75"/></marker>
          <marker id="sandbox-deployment-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#bf4520"/></marker>
          <marker id="sandbox-deployment-arrow-link" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#2e5aa8"/></marker>
        </defs>
        <rect width="100%" height="100%" fill="#f5f5f5"/>
        <!-- 3 Zones -->
        <rect x="24" y="36" width="208" height="316" rx="8" fill="#2d3142" stroke="#2d3142" stroke-width="0.8" stroke-dasharray="4,4" fill-opacity="0.02" stroke-opacity="0.20"/>
        <rect x="40" y="40" width="112" height="12" rx="2" fill="#f5f5f5"/>
        <text x="96" y="49" fill="#5a6580" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.14em">OPERATOR / VPN</text>
        <rect x="268" y="36" width="320" height="316" rx="8" fill="#2d3142" stroke="#2d3142" stroke-width="0.8" stroke-dasharray="4,4" fill-opacity="0.02" stroke-opacity="0.20"/>
        <rect x="284" y="40" width="168" height="12" rx="2" fill="#f5f5f5"/>
        <text x="368" y="49" fill="#5a6580" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.14em">SANDBOX · GCP / AWS</text>
        <rect x="624" y="36" width="312" height="316" rx="8" fill="#2d3142" stroke="#2d3142" stroke-width="0.8" stroke-dasharray="4,4" fill-opacity="0.02" stroke-opacity="0.20"/>
        <rect x="640" y="40" width="144" height="12" rx="2" fill="#f5f5f5"/>
        <text x="712" y="49" fill="#5a6580" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.14em">STATE &amp; REGISTRY</text>
        <!-- Network paths (drawn before nodes) -->
        <!-- 1. Private Ingress -> API Service -->
        <path d="M 208,168 H 248 Q 256,168 256,160 V 128 Q 256,120 264,120 H 296" fill="none" stroke="#2e5aa8" stroke-width="1.2" marker-end="url(#sandbox-deployment-arrow-link)"/>
        <!-- 2. API Service -> Private Postgres (focal DB path) -->
        <path d="M 556,104 H 660" fill="none" stroke="#bf4520" stroke-width="1.4" marker-end="url(#sandbox-deployment-arrow-accent)"/>
        <!-- 3. API Service -> Temporal Cloud (fanned port) -->
        <path d="M 556,136 H 596 Q 604,136 604,144 V 188 Q 604,196 612,196 H 660" fill="none" stroke="#2e5aa8" stroke-width="1.2" marker-end="url(#sandbox-deployment-arrow-link)"/>
        <!-- 4. Worker -> Private Postgres -->
        <path d="M 556,248 H 604 Q 612,248 612,240 V 124 Q 612,116 620,116 H 660" fill="none" stroke="#2e5aa8" stroke-width="1.2" marker-end="url(#sandbox-deployment-arrow-link)"/>
        <!-- 5. Worker -> Temporal Cloud -->
        <path d="M 556,268 H 596 Q 604,268 604,260 V 216 Q 604,208 612,208 H 660" fill="none" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#sandbox-deployment-arrow)"/>
        <!-- 6. Worker -> Artifact Registry (image pull) -->
        <path d="M 556,296 H 660" fill="none" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4" marker-end="url(#sandbox-deployment-arrow)"/>
        <!-- Path labels -->
        <rect x="220" y="98" width="60" height="12" rx="2" fill="#f5f5f5"/>
        <text x="250" y="107" fill="#2e5aa8" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">HTTPS:443</text>
        <rect x="576" y="84" width="60" height="12" rx="2" fill="#f5f5f5"/>
        <text x="606" y="93" fill="#bf4520" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">TLS:5432</text>
        <rect x="572" y="176" width="64" height="12" rx="2" fill="#f5f5f5"/>
        <text x="604" y="185" fill="#2e5aa8" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">GRPC:7233</text>
        <rect x="576" y="276" width="60" height="12" rx="2" fill="#f5f5f5"/>
        <text x="606" y="285" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">PULL:443</text>
        <!-- Node 1: Private Ingress -->
        <rect x="44" y="128" width="164" height="84" rx="6" fill="#f5f5f5"/>
        <rect x="44" y="128" width="164" height="84" rx="6" fill="#2d3142" stroke="#2d3142" stroke-width="1" fill-opacity="0.03" stroke-opacity="0.30"/>
        <rect x="52" y="136" width="32" height="12" rx="2" fill="none" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.25"/>
        <text x="68" y="145" fill="#5a6580" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">NET</text>
        <text x="126" y="164" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Internal Ingress</text>
        <rect x="52" y="178" width="148" height="24" rx="4" fill="#2d3142" stroke="#4f5d75" stroke-width="0.8" fill-opacity="0.05"/>
        <text x="60" y="194" fill="#2d3142" font-size="11" font-family="'Geist', system-ui, sans-serif">internal-lb</text>
        <text x="192" y="194" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">TLS 1.3</text>
        <!-- Node 2: API Service (x2) -->
        <rect x="296" y="72" width="260" height="116" rx="6" fill="#f5f5f5"/>
        <rect x="296" y="72" width="260" height="116" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <rect x="304" y="80" width="32" height="12" rx="2" fill="none" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.40"/>
        <text x="320" y="89" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">POD</text>
        <rect x="520" y="80" width="28" height="12" rx="2" fill="none" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.40"/>
        <text x="534" y="89" fill="#2d3142" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">x2</text>
        <text x="426" y="108" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Control Plane API</text>
        <rect x="304" y="122" width="244" height="24" rx="4" fill="#2d3142" stroke="#4f5d75" stroke-width="0.8" fill-opacity="0.05"/>
        <text x="312" y="138" fill="#2d3142" font-size="11" font-family="'Geist', system-ui, sans-serif">fastapi-api</text>
        <text x="540" y="138" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">v0.1.0</text>
        <rect x="304" y="154" width="244" height="24" rx="4" fill="#2d3142" stroke="#4f5d75" stroke-width="0.8" fill-opacity="0.05"/>
        <text x="312" y="170" fill="#2d3142" font-size="11" font-family="'Geist', system-ui, sans-serif">opa-policy-cli</text>
        <text x="540" y="170" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">v1.22.2</text>
        <!-- Node 3: Temporal Worker (x1) -->
        <rect x="296" y="216" width="260" height="100" rx="6" fill="#f5f5f5"/>
        <rect x="296" y="216" width="260" height="100" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <rect x="304" y="224" width="32" height="12" rx="2" fill="none" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.40"/>
        <text x="320" y="233" fill="#2d3142" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">POD</text>
        <rect x="520" y="224" width="28" height="12" rx="2" fill="none" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.40"/>
        <text x="534" y="233" fill="#2d3142" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">x1</text>
        <text x="426" y="252" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Orchestration Worker</text>
        <rect x="304" y="268" width="244" height="24" rx="4" fill="#2d3142" stroke="#4f5d75" stroke-width="0.8" fill-opacity="0.05"/>
        <text x="312" y="284" fill="#2d3142" font-size="11" font-family="'Geist', system-ui, sans-serif">temporal-worker</text>
        <text x="540" y="284" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">v0.1.0</text>
        <!-- Node 4: Private Postgres (Focal) -->
        <rect x="660" y="64" width="248" height="84" rx="6" fill="#f5f5f5"/>
        <rect x="660" y="64" width="248" height="84" rx="6" fill="#bf4520" stroke="#bf4520" stroke-width="1.2" fill-opacity="0.08"/>
        <rect x="668" y="72" width="52" height="12" rx="2" fill="none" stroke="#bf4520" stroke-width="0.8" stroke-opacity="0.50"/>
        <text x="694" y="81" fill="#bf4520" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">MANAGED</text>
        <text x="784" y="100" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Private Postgres</text>
        <rect x="668" y="114" width="232" height="24" rx="4" fill="#2d3142" stroke="#4f5d75" stroke-width="0.8" fill-opacity="0.05"/>
        <text x="676" y="130" fill="#2d3142" font-size="11" font-family="'Geist', system-ui, sans-serif">cloudsql / rds</text>
        <text x="892" y="130" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">pg-16</text>
        <!-- Node 5: Temporal Cloud -->
        <rect x="660" y="160" width="248" height="84" rx="6" fill="#f5f5f5"/>
        <rect x="660" y="160" width="248" height="84" rx="6" fill="#2d3142" stroke="#4f5d75" stroke-width="1" fill-opacity="0.05"/>
        <rect x="668" y="168" width="52" height="12" rx="2" fill="none" stroke="#4f5d75" stroke-width="0.8" stroke-opacity="0.45"/>
        <text x="694" y="177" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">MANAGED</text>
        <text x="784" y="196" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Temporal Cloud</text>
        <rect x="668" y="210" width="232" height="24" rx="4" fill="#2d3142" stroke="#4f5d75" stroke-width="0.8" fill-opacity="0.05"/>
        <text x="676" y="226" fill="#2d3142" font-size="11" font-family="'Geist', system-ui, sans-serif">namespace-tls</text>
        <text x="892" y="226" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">api-key</text>
        <!-- Node 6: Artifact Registry -->
        <rect x="660" y="256" width="248" height="84" rx="6" fill="#f5f5f5"/>
        <rect x="660" y="256" width="248" height="84" rx="6" fill="#2d3142" stroke="#4f5d75" stroke-width="1" fill-opacity="0.05"/>
        <rect x="668" y="264" width="52" height="12" rx="2" fill="none" stroke="#4f5d75" stroke-width="0.8" stroke-opacity="0.45"/>
        <text x="694" y="273" fill="#4f5d75" font-size="7" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">MANAGED</text>
        <text x="784" y="292" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Container Registry</text>
        <rect x="668" y="306" width="232" height="24" rx="4" fill="#2d3142" stroke="#4f5d75" stroke-width="0.8" fill-opacity="0.05"/>
        <text x="676" y="322" fill="#2d3142" font-size="11" font-family="'Geist', system-ui, sans-serif">gar / ecr-repo</text>
        <text x="892" y="322" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">sha256</text>
        <!-- Legend strip -->
        <line x1="24" y1="376" x2="936" y2="376" stroke="#2d3142" stroke-width="0.8" stroke-opacity="0.12"/>
        <text x="24" y="396" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.18em">LEGEND</text>
        <rect x="24" y="408" width="14" height="10" rx="2" fill="#bf4520" stroke="#bf4520" stroke-width="1" fill-opacity="0.08"/>
        <text x="44" y="416" fill="#4f5d75" font-size="8.5" font-family="'Geist', system-ui, sans-serif">Migration prerequisite (Postgres)</text>
        <line x1="256" y1="413" x2="284" y2="413" stroke="#2e5aa8" stroke-width="1.2" marker-end="url(#sandbox-deployment-arrow-link)"/>
        <text x="292" y="416" fill="#4f5d75" font-size="8.5" font-family="'Geist', system-ui, sans-serif">Cross-zone TLS</text>
        <line x1="412" y1="413" x2="440" y2="413" stroke="#4f5d75" stroke-width="1" stroke-dasharray="5,4" marker-end="url(#sandbox-deployment-arrow)"/>
        <text x="448" y="416" fill="#4f5d75" font-size="8.5" font-family="'Geist', system-ui, sans-serif">Digest image pull</text>
        <text x="588" y="416" fill="#5a6580" font-size="8.5" font-family="'Geist', system-ui, sans-serif" font-style="italic">Azure deployment target deferred</text>
      </svg>
