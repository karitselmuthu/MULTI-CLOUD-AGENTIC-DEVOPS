# Week 1: request intake and audit foundation

Status: implementation slice 1. Roadmap source: Enterprise Multi-Cloud Agentic DevOps Roadmap v2.0, pages 2 and 5.

## Scope

- Validate AWS and Azure intake requests with an explicit application, infrastructure target, environment, requester and approval intent.
- Persist one workflow ID and `request.received` audit event per accepted request.
- Require an `Idempotency-Key`; return the original workflow for an exact duplicate and HTTP 409 for a changed payload.
- Serve `/health`, `/requests`, and `/workflows/{id}`.
- Keep all requests in `received` state. This slice does not plan, approve, provision or deploy.

## Boundaries

`approval.required=true` only records the need for approval. It is never proof of authorization. No endpoint calls a cloud API or executes Terraform. The requester is self asserted until identity integration is added. Do not expose this API to untrusted networks.

## Exit checks

- AWS and Azure request acceptance and retrieval.
- Invalid cloud, disabled approval, missing idempotency key and duplicate key conflict rejected.
- One audit event for an accepted request; no duplicate event for a replay.
- PostgreSQL-backed records survive API process restart when the same database is used.

## Next slice

Week 2 adds Temporal workflows, mock planning and execution activities, worker restart recovery, approval signals and state transitions. The Phase 1 exit gate remains open until those tests pass.

## Request validation & idempotency flow

<svg viewBox="0 0 960 600" xmlns="http://www.w3.org/2000/svg" role="img" aria-labelledby="intake-validation-flow-title intake-validation-flow-desc" id="intake-validation-flow-root">
        <title id="intake-validation-flow-title">Request validation and idempotent persistence</title>
        <desc id="intake-validation-flow-desc">Flowchart of POST /requests validating RequestCreate and Idempotency-Key, rejecting malformed inputs with 422, persisting new workflows with 202, rejecting key conflicts with 409, and replaying matching digests with 202.</desc>
        <defs>
      <style>#intake-validation-flow-root { --color-paper:#f5f5f5; --color-ink:#2d3142; --color-muted:#4f5d75; --color-accent:#bf4520; --font-sans:'Geist',system-ui,sans-serif; --font-serif:'Instrument Serif','Noto Serif',serif; --font-mono:'Geist Mono',ui-monospace,monospace; }
      #intake-validation-flow-root { font-family: var(--font-sans); color: var(--color-ink); }
      #intake-validation-flow-root .diagram-container { width:100%; overflow-x:auto; }
      @media print {
#intake-validation-flow-root .diagram-container { overflow-x: visible; }
}</style>
          <marker id="intake-validation-flow-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#4f5d75"/></marker>
          <marker id="intake-validation-flow-arrow-accent" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto"><polygon points="0 0, 8 3, 0 6" fill="#bf4520"/></marker>
        </defs>
        <rect width="100%" height="100%" fill="#f5f5f5"/>
        <!-- Arrows first -->
        <!-- Start -> D1 -->
        <line x1="320" y1="84" x2="320" y2="116" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#intake-validation-flow-arrow)"/>
        <!-- D1 NO -> 422 -->
        <line x1="420" y1="164" x2="544" y2="164" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#intake-validation-flow-arrow)"/>
        <!-- D1 YES -> D2 -->
        <line x1="320" y1="212" x2="320" y2="248" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#intake-validation-flow-arrow)"/>
        <!-- D2 NO -> Persist -->
        <line x1="420" y1="296" x2="520" y2="296" stroke="#bf4520" stroke-width="1.4" marker-end="url(#intake-validation-flow-arrow-accent)"/>
        <!-- Persist -> 202 New -->
        <line x1="704" y1="296" x2="764" y2="296" stroke="#bf4520" stroke-width="1.4" marker-end="url(#intake-validation-flow-arrow-accent)"/>
        <!-- D2 YES -> D3 -->
        <line x1="320" y1="344" x2="320" y2="380" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#intake-validation-flow-arrow)"/>
        <!-- D3 NO -> 409 -->
        <line x1="420" y1="428" x2="544" y2="428" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#intake-validation-flow-arrow)"/>
        <!-- D3 YES -> 202 Replay -->
        <line x1="320" y1="476" x2="320" y2="512" stroke="#4f5d75" stroke-width="1.2" marker-end="url(#intake-validation-flow-arrow)"/>
        <!-- Label masks (6-10px off line) -->
        <g font-family="'Geist Mono', ui-monospace, monospace" font-size="8" text-anchor="middle" letter-spacing="0.10em">
          <rect x="468" y="144" width="28" height="12" rx="2" fill="#f5f5f5"/><text x="482" y="153" fill="#4f5d75">NO</text>
          <rect x="330" y="222" width="32" height="12" rx="2" fill="#f5f5f5"/><text x="346" y="231" fill="#4f5d75">YES</text>
          <rect x="456" y="276" width="28" height="12" rx="2" fill="#f5f5f5"/><text x="470" y="285" fill="#bf4520">NO</text>
          <rect x="330" y="354" width="32" height="12" rx="2" fill="#f5f5f5"/><text x="346" y="363" fill="#4f5d75">YES</text>
          <rect x="468" y="408" width="28" height="12" rx="2" fill="#f5f5f5"/><text x="482" y="417" fill="#4f5d75">NO</text>
          <rect x="330" y="486" width="32" height="12" rx="2" fill="#f5f5f5"/><text x="346" y="495" fill="#4f5d75">YES</text>
        </g>
        <!-- Start oval -->
        <rect x="220" y="36" width="200" height="48" rx="20" fill="#2d3142" stroke="#2d3142" stroke-width="1" fill-opacity="0.03" stroke-opacity="0.30"/>
        <text x="320" y="64" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">POST /requests</text>
        <!-- Diamond 1: Valid schema & key? -->
        <polygon points="320,116 420,164 320,212 220,164" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <text x="320" y="160" fill="#2d3142" font-size="11.5" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Valid GCP / AWS</text>
        <text x="320" y="174" fill="#2d3142" font-size="11.5" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">schema &amp; key?</text>
        <!-- End oval: 422 -->
        <rect x="544" y="140" width="160" height="48" rx="20" fill="#2d3142" stroke="#2d3142" stroke-width="1" fill-opacity="0.03" stroke-opacity="0.30"/>
        <text x="624" y="162" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">HTTP 422</text>
        <text x="624" y="178" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">validation error</text>
        <!-- Diamond 2: Key exists in DB? -->
        <polygon points="320,248 420,296 320,344 220,296" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <text x="320" y="292" fill="#2d3142" font-size="11.5" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Idempotency-Key</text>
        <text x="320" y="306" fill="#2d3142" font-size="11.5" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">already stored?</text>
        <!-- Step: Persist workflow + audit -->
        <rect x="520" y="268" width="184" height="56" rx="6" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <text x="612" y="292" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">Insert workflow + audit</text>
        <text x="612" y="308" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">status = received</text>
        <!-- End oval: 202 Created (Focal) -->
        <rect x="764" y="268" width="160" height="56" rx="20" fill="#bf4520" stroke="#bf4520" stroke-width="1.2" fill-opacity="0.08"/>
        <text x="844" y="292" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">HTTP 202</text>
        <text x="844" y="308" fill="#bf4520" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">workflow accepted</text>
        <!-- Diamond 3: Digest matches? -->
        <polygon points="320,380 420,428 320,476 220,428" fill="#ffffff" stroke="#2d3142" stroke-width="1"/>
        <text x="320" y="424" fill="#2d3142" font-size="11.5" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">SHA-256 digest</text>
        <text x="320" y="438" fill="#2d3142" font-size="11.5" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">matches row?</text>
        <!-- End oval: 409 -->
        <rect x="544" y="404" width="160" height="48" rx="20" fill="#2d3142" stroke="#2d3142" stroke-width="1" fill-opacity="0.03" stroke-opacity="0.30"/>
        <text x="624" y="426" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">HTTP 409</text>
        <text x="624" y="442" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">key conflict</text>
        <!-- End oval: 202 Replay -->
        <rect x="232" y="512" width="176" height="48" rx="20" fill="#2d3142" stroke="#2d3142" stroke-width="1" fill-opacity="0.03" stroke-opacity="0.30"/>
        <text x="320" y="534" fill="#2d3142" font-size="12" font-weight="600" font-family="'Geist', system-ui, sans-serif" text-anchor="middle">HTTP 202 Replay</text>
        <text x="320" y="550" fill="#4f5d75" font-size="9" font-family="'Geist Mono', ui-monospace, monospace" text-anchor="middle">original workflow</text>
      </svg>
