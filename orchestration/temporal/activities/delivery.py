"""Delivery activity supporting dual-mode execution (mock default, live infra handoff/optional Helm)."""

from datetime import datetime, timedelta, timezone
import json
import os
import re
from typing import Callable

from temporalio import activity

from apps.api.contracts import RequestCreate
from deployments.gitops.mock import MockGitOps
from deployments.live.executor import LiveExecutionConfig, deploy_application, execution_mode
from gateways.mcp.gateway import MCPGateway, OpaPolicy, ToolContext
from integrations.github.mock import MockRepositoryAdapter
from orchestration.state.contracts import ApprovalCheck
from orchestration.state.delivery import DeliveryReport
from security.identity.tokens import AgentClaims, TokenVerifier
from security.supply_chain.provenance import MockAttestor, mock_sbom
from security.supply_chain.scanning import blocking, mock_scan


def simulate_delivery(value: ApprovalCheck, *, content: str | None = None, healthy: bool = True,
                      admission: Callable[[str], bool] | None = None) -> DeliveryReport:
    request = RequestCreate.model_validate_json(value.request_json)
    content = content or (
        "from fastapi import FastAPI\n"
        "app = FastAPI()\n"
        "@app.get('/health')\n"
        "def health():\n"
        "    return {'status': 'ok'}\n"
    )
    findings = mock_scan(content)
    if blocking(findings):
        raise ValueError("blocking security finding in generated code")
    pr = MockRepositoryAdapter().propose(
        request.application.repository, value.plan.workflow_id, content
    )
    # The mock CI gate is deterministic: the generated source must compile.
    compile(content, "generated_service.py", "exec")
    admitted = admission(pr.commit_digest) if admission is not None else False
    if not admitted:
        raise PermissionError("mock supply-chain admission denied")
    deployment = MockGitOps().reconcile(pr.commit_digest, healthy=healthy)
    return DeliveryReport(
        workflow_id=value.plan.workflow_id,
        plan_digest=value.plan.digest,
        branch=pr.branch,
        pull_request=pr.url,
        commit_digest=pr.commit_digest,
        image_ref=f"mock.registry.invalid/{request.cloud.value}/{request.application.name}@sha256:{pr.commit_digest}",
        ci_passed=True,
        security_passed=True,
        supply_chain_passed=True,
        deployment_status=deployment.status,
        deployment_revision=deployment.revision,
    )


def _deliver_live(value: ApprovalCheck) -> DeliveryReport:
    request = RequestCreate.model_validate_json(value.request_json)
    cfg = LiveExecutionConfig.from_env()
    if cfg.image_ref:
        verifier = TokenVerifier(os.environ.get("AGENT_SIGNING_KEY", "").encode())
        agent_token = verifier.sign(AgentClaims(
            role="devops", workflow_id=value.plan.workflow_id,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
        ))
        context = ToolContext(
            workflow_id=value.plan.workflow_id,
            plan_digest=value.plan.digest,
            environment=request.environment.value,
            requester=request.requester,
            change_record=request.approval.change_record,
        )
        gateway = MCPGateway(verifier, OpaPolicy())
        gateway.call(agent_token, "helm.deploy", context, value.approval_token)
        if cfg.argocd_app:
            gateway.call(agent_token, "argocd.sync", context, value.approval_token)

    safe = re.sub(r"[^A-Za-z0-9_.-]", "_", value.plan.workflow_id)
    outputs_path = cfg.artifacts_dir / safe / "outputs.json"
    outputs = json.loads(outputs_path.read_text()) if outputs_path.is_file() else {}
    report = deploy_application(value.plan.workflow_id, request, value.plan.digest, outputs, config=cfg)
    if request.infrastructure.module == "ephemeral-app" and not cfg.image_ref:
        report.deployment_status = "ephemeral_ready"
    return report


@activity.defn
async def deliver_mock_plan(value: ApprovalCheck) -> DeliveryReport:
    if execution_mode() == "live":
        return _deliver_live(value)

    attestor = MockAttestor(os.environ.get("AGENT_SIGNING_KEY", "").encode())
    materials = mock_sbom(["generated-fastapi-source"])

    def admit(commit_digest: str) -> bool:
        provenance = attestor.attest(
            tenant="local", workflow_id=value.plan.workflow_id,
            plan_digest=value.plan.digest, source_digest=commit_digest,
            image_digest=commit_digest, materials=materials,
        )
        return attestor.admit(
            provenance, tenant="local", workflow_id=value.plan.workflow_id,
            plan_digest=value.plan.digest, image_digest=commit_digest,
            materials=materials,
        )

    return simulate_delivery(value, admission=admit)
