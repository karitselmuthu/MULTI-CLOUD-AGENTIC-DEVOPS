# Local workflow recovery runbook

1. Check PostgreSQL health with the API `/health` route and inspect the workflow row and audit events.
2. Check the Temporal worker and task queue. Restart the worker; the dispatcher retries `received` requests using the workflow ID as an idempotent Temporal identifier.
3. Query `/workflows/{id}`. For `awaiting_approval`, verify the plan digest and issue a fresh scoped approval through the external approver process. Do not reuse an expired approval.
4. For a failed mock delivery, inspect the report and OPA decision before retrying. Never apply Terraform based only on the mock plan digest.
5. The file-backed `MockRecoveryStore` test checks a snapshot checksum and tenant before restore. This is not a PostgreSQL or Temporal disaster-recovery procedure.

This runbook is a local fixture. A production runbook still needs on-call ownership, backup location, recovery objectives, and a tested database plus Temporal restore exercise.

## Workflow lifecycle & recovery paths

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
