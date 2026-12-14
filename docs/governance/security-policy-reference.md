# Security policy reference (local draft)

The mock tool gateway denies by default. The planning agent can read the catalog for its workflow; the DevOps agent can call `mock.execute` only with a matching workflow and valid plan-bound approval outside production. The sandbox Terraform plan policy blocks missing approval, digest mismatch, deletes, unapproved resources, public AWS subnets, GCP auto-created subnetworks or mutable Artifact Registry repositories, <!-- public Azure registries (commented out for future Azure support), --> and missing required tags or labels.

These rules are executable in `security/opa/tools.rego` and `infrastructure/policies/sandbox_plan.rego`. They are local prototypes; there is no cloud executor or organization-approved policy bundle connected yet.

## Defense-in-depth governance & policy stack

<svg viewBox="0 0 960 480" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="governance-control-stack-title governance-control-stack-desc" id="governance-control-stack-root">
        <title id="governance-control-stack-title">Defense-in-depth governance and policy stack</title>
        <desc id="governance-control-stack-desc">Five-layer compensating security stack from schema intake and LangGraph target lock through focal signed-approval OPA gating, Terraform plan policy, and supply-chain admission, with remaining live residual risk stated explicitly.</desc>
        <defs>
      <style>#governance-control-stack-root { --color-paper:#f5f5f5; --color-ink:#2d3142; --color-muted:#4f5d75; --color-accent:#bf4520; --font-sans:'Geist',system-ui,sans-serif; --font-serif:'Instrument Serif','Noto Serif',serif; --font-mono:'Geist Mono',ui-monospace,monospace; }
      #governance-control-stack-root { font-family: var(--font-sans); color: var(--color-ink); }
      #governance-control-stack-root .diagram-container { width:100%; overflow-x:auto; }
      @media print {
#governance-control-stack-root .diagram-container { overflow-x: visible; }
}</style></defs>
        <rect width="100%" height="100%" fill="#f5f5f5"/>
        <!-- Direction column -->
        <text x="64" y="56" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.16em">INTAKE</text>
        <line x1="64" y1="68" x2="64" y2="344" stroke="#2d3142" stroke-width="1" stroke-opacity="0.30"/>
        <polygon points="60,344 68,344 64,352" fill="#4f5d75"/>
        <text x="64" y="368" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle" letter-spacing="0.16em">ADMIT</text>
        <line x1="120" y1="68" x2="920" y2="68" stroke="#2d3142" stroke-width="1" stroke-opacity="0.12"/>
        <line x1="120" y1="348" x2="920" y2="348" stroke="#2d3142" stroke-width="1" stroke-opacity="0.12"/>
        <!-- C1 -->
        <rect x="120" y="68" width="800" height="56" fill="#ffffff"/>
        <line x1="120" y1="124" x2="920" y2="124" stroke="#2d3142" stroke-width="1" stroke-opacity="0.12"/>
        <text x="140" y="100" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">C1</text>
        <text x="208" y="102" fill="#2d3142" font-size="14" font-weight="600" font-family="'Geist', system-ui, sans-serif">Intake Schema &amp; Idempotency</text>
        <text x="900" y="100" fill="#4f5d75" font-size="10" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">Pydantic extra=forbid · SHA-256 key lock</text>
        <!-- C2 -->
        <rect x="120" y="124" width="800" height="56" fill="#f5f5f5"/>
        <line x1="120" y1="180" x2="920" y2="180" stroke="#2d3142" stroke-width="1" stroke-opacity="0.12"/>
        <text x="140" y="156" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">C2</text>
        <text x="208" y="158" fill="#2d3142" font-size="14" font-weight="600" font-family="'Geist', system-ui, sans-serif">Planner Target Lock</text>
        <text x="900" y="156" fill="#4f5d75" font-size="10" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">LangGraph · blocks cloud/env drift &amp; unknown modules</text>
        <!-- C3 (FOCAL) -->
        <rect x="120" y="180" width="800" height="56" fill="#bf4520" fill-opacity="0.08"/>
        <rect x="120" y="180" width="800" height="56" fill="none" stroke="#bf4520" stroke-width="1"/>
        <text x="140" y="212" fill="#bf4520" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" font-weight="600" letter-spacing="0.14em">C3</text>
        <text x="208" y="214" fill="#2d3142" font-size="14" font-weight="600" font-family="'Geist', system-ui, sans-serif">Signed Approval &amp; OPA Tool Gate</text>
        <text x="900" y="212" fill="#bf4520" font-size="10" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">HMAC plan-digest binding · deny-default tools.rego</text>
        <!-- C4 -->
        <rect x="120" y="236" width="800" height="56" fill="#f5f5f5"/>
        <line x1="120" y1="292" x2="920" y2="292" stroke="#2d3142" stroke-width="1" stroke-opacity="0.12"/>
        <text x="140" y="268" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">C4</text>
        <text x="208" y="270" fill="#2d3142" font-size="14" font-weight="600" font-family="'Geist', system-ui, sans-serif">Terraform Plan Policy</text>
        <text x="900" y="268" fill="#4f5d75" font-size="10" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">sandbox_plan.rego · blocks deletes, public net, untagged</text>
        <!-- C5 -->
        <rect x="120" y="292" width="800" height="56" fill="#ececec"/>
        <text x="140" y="324" fill="#4f5d75" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.14em">C5</text>
        <text x="208" y="326" fill="#2d3142" font-size="14" font-weight="600" font-family="'Geist', system-ui, sans-serif">Supply-Chain &amp; Audit Chain</text>
        <text x="900" y="324" fill="#4f5d75" font-size="10" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="end">SARIF / SBOM provenance gate · hash-chained evidence</text>
        <!-- Residual risk statement -->
        <text x="120" y="396" fill="#bf4520" font-size="8" font-family="'Geist Mono', ui-monospace, monospace" letter-spacing="0.16em">RESIDUAL RISK</text>
        <text x="240" y="396" fill="#4f5d75" font-size="9.5" font-family="'Geist', system-ui, sans-serif" font-style="italic">Local HMAC keys, mock scanners, and synthetic plan JSON remain until enterprise IdP, KMS, and binary plan hashing connect.</text>
        <text x="240" y="416" fill="#5a6580" font-size="9" font-family="'Geist Mono', ui-monospace, monospace">GCP + AWS rules active · Azure policy rules retained/commented for future rollout</text>
      </svg>
