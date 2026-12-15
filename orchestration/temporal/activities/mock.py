"""Workflow activities supporting dual-mode execution (mock default, live/ephemeral opt-in).

Source: https://docs.temporal.io/develop/python/activities/basics
"""

import os
from datetime import datetime, timedelta, timezone

from temporalio import activity

from agents.knowledge.retrieval import create_index
from agents.planning.graph import build_graph
from agents.shared.tools import MockModuleCatalog
from apps.api.contracts import RequestCreate
from deployments.live.ephemeral import plan_ephemeral_app, provision_ephemeral_app, teardown_ephemeral_app
from deployments.live.executor import apply_infrastructure, execution_mode, plan_infrastructure, target_specs_for
from gateways.llm.model import MockModelGateway, ModelRequirements, ProviderProfile, RoutedModelGateway
from gateways.mcp.gateway import MCPGateway, OpaPolicy, ToolContext, approval_matches
from observability.otel.correlation import workflow_span
from observability.otel.model import TracedModelGateway, configured_langfuse_client
from orchestration.state.contracts import ApprovalCheck, MockPlan, WorkflowInput
from security.identity.tokens import AgentClaims, ApprovalClaims, TokenVerifier


def _context(value: ApprovalCheck) -> ToolContext:
    request = RequestCreate.model_validate_json(value.request_json)
    return ToolContext(
        workflow_id=value.plan.workflow_id,
        plan_digest=value.plan.digest,
        environment=request.environment.value,
        requester=request.requester,
        change_record=request.approval.change_record,
    )


def _verifier() -> TokenVerifier:
    secret = os.environ.get("AGENT_SIGNING_KEY", "").encode()
    return TokenVerifier(secret)


@activity.defn
async def prepare_mock_plan(value: WorkflowInput) -> MockPlan:
    if execution_mode() == "live":
        request = RequestCreate.model_validate_json(value.request_json)
        if not MockModuleCatalog().supports(request.cloud, request.infrastructure.module):
            raise ValueError("unsupported module for cloud")
        verifier = _verifier()
        planning_token = verifier.sign(AgentClaims(
            role="planning", workflow_id=value.workflow_id,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
        ))
        MCPGateway(verifier, OpaPolicy()).call(
            planning_token,
            "terraform.plan",
            ToolContext(
                workflow_id=value.workflow_id,
                plan_digest="0" * 64,
                environment=request.environment.value,
                requester=request.requester,
                change_record=request.approval.change_record,
            ),
        )
        if request.infrastructure.module == "ephemeral-app":
            with workflow_span(value.workflow_id, "workflow.planning.ephemeral"):
                digest, _ = plan_ephemeral_app(value.workflow_id, request)
            return MockPlan(
                workflow_id=value.workflow_id,
                cloud=request.cloud.value,
                environment=request.environment.value,
                application=request.application.name,
                digest=digest,
                sources=("k8s://shared-platform",),
            )
        with workflow_span(value.workflow_id, "workflow.planning.live"):
            artifact = plan_infrastructure(value.workflow_id, request)
        return MockPlan(
            workflow_id=value.workflow_id,
            cloud=request.cloud.value,
            environment=request.environment.value,
            application=request.application.name,
            digest=artifact.plan_sha256,
            sources=tuple(f"terraform://{spec.root}" for spec in target_specs_for(request)),
        )

    knowledge_url = os.environ.get("QDRANT_URL")
    knowledge = create_index(knowledge_url, os.environ.get("QDRANT_API_KEY")) if knowledge_url else None
    tenant = os.environ.get("KNOWLEDGE_TENANT") if knowledge else None
    roles = tuple(role.strip() for role in os.environ.get("KNOWLEDGE_ROLES", "").split(",") if role.strip())
    gateway = RoutedModelGateway([
        (ProviderProfile("local-fast", 1, 100, 0.0, frozenset({"local"})), MockModelGateway()),
        (ProviderProfile("local-reasoning", 3, 500, 0.0, frozenset({"local"})), MockModelGateway()),
    ], ModelRequirements(min_reasoning=2, residency="local"))
    langfuse = configured_langfuse_client() if os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY") else None
    traced = TracedModelGateway(gateway, langfuse)
    with workflow_span(value.workflow_id, "workflow.planning"):
        return build_graph(traced, knowledge=knowledge, tenant=tenant, roles=roles).invoke({"value": value})["plan"]


@activity.defn
async def verify_mock_approval(value: ApprovalCheck) -> bool:
    verifier = _verifier()
    try:
        approval = verifier.verify(value.approval_token, ApprovalClaims)
    except PermissionError:
        return False
    return approval_matches(approval, _context(value))


@activity.defn
async def execute_mock_plan(value: ApprovalCheck) -> str:
    verifier = _verifier()
    agent_token = verifier.sign(AgentClaims(
        role="devops", workflow_id=value.plan.workflow_id,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
    ))
    gateway = MCPGateway(verifier, OpaPolicy())
    if execution_mode() == "live":
        request = RequestCreate.model_validate_json(value.request_json)
        if request.infrastructure.module == "ephemeral-app":
            gateway.call(agent_token, "k8s.provision", _context(value), value.approval_token)
            provision_ephemeral_app(value.plan.workflow_id, request, value.plan.digest)
            return f"provisioned:{value.plan.workflow_id}:{value.plan.digest}"
        gateway.call(agent_token, "terraform.apply", _context(value), value.approval_token)
        apply_infrastructure(value.plan.workflow_id, request, value.plan.digest)
        return f"applied:{value.plan.workflow_id}:{value.plan.digest}"

    gateway.call(agent_token, "mock.execute", _context(value), value.approval_token)
    return f"simulated:{value.plan.workflow_id}:{value.plan.digest}"


@activity.defn
async def teardown_ephemeral_plan(value: ApprovalCheck) -> str:
    verifier = _verifier()
    agent_token = verifier.sign(AgentClaims(
        role="devops", workflow_id=value.plan.workflow_id,
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
    ))
    gateway = MCPGateway(verifier, OpaPolicy())
    gateway.call(agent_token, tool="k8s.teardown", context=_context(value), approval_token=value.approval_token)
    if execution_mode() == "live":
        request = RequestCreate.model_validate_json(value.request_json)
        if request.infrastructure.module == "ephemeral-app":
            teardown_ephemeral_app(value.plan.workflow_id, request)
    return f"destroyed:{value.plan.workflow_id}"
