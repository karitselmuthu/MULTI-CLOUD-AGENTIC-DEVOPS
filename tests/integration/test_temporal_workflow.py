import asyncio
import json
import os
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from temporalio.testing import WorkflowEnvironment
from temporalio.worker import Worker
from temporalio import activity
from temporalio.client import WorkflowFailureError

from orchestration.state.contracts import WorkflowInput
from orchestration.temporal.activities.mock import (
    execute_mock_plan,
    prepare_mock_plan,
    teardown_ephemeral_plan,
    verify_mock_approval,
)
from orchestration.temporal.activities.delivery import deliver_mock_plan
from orchestration.temporal.workflows.request import RequestWorkflow
from apps.api.contracts import RequestCreate
from security.identity.tokens import ApprovalClaims, TokenVerifier


SIGNING_KEY = "local-test-signing-key-with-32-plus-bytes"


@pytest.fixture(autouse=True)
def signing_key(monkeypatch):
    monkeypatch.setenv("AGENT_SIGNING_KEY", SIGNING_KEY)


def approval_token(plan, payload):
    request = RequestCreate.model_validate_json(payload)
    return TokenVerifier(SIGNING_KEY.encode()).sign(ApprovalClaims(
        workflow_id=plan.workflow_id, plan_digest=plan.digest,
        environment=request.environment.value, requester=request.requester,
        change_record=request.approval.change_record,
        approver="reviewer@example.com",
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=5),
    ))


def request_json(cloud, environment):
    return json.dumps({
        "cloud": cloud, "environment": environment, "requester": "engineer@example.com",
        "application": {"name": "sample-api", "repository": "https://github.com/example/sample-api"},
        "infrastructure": {"region": "us-east-1", "module": "sandbox-api"},
        "approval": {"required": True},
    })


async def wait_for_status(handle, expected):
    for _ in range(100):
        if await handle.query(RequestWorkflow.get_status) == expected:
            return
        await asyncio.sleep(0.05)
    raise AssertionError(f"workflow did not reach {expected}")


@pytest.mark.asyncio
async def test_approval_digest_and_worker_restart():
    workflow_id = str(uuid4())
    value = WorkflowInput(
        workflow_id=workflow_id,
        request_json=request_json("aws", "sandbox"),
    )
    queue = str(uuid4())
    async with await WorkflowEnvironment.start_local() as env:
        async with Worker(
            env.client, task_queue=queue, workflows=[RequestWorkflow],
            activities=[prepare_mock_plan, verify_mock_approval, execute_mock_plan, deliver_mock_plan],
        ):
            handle = await env.client.start_workflow(RequestWorkflow.run, value, id=workflow_id, task_queue=queue)
            await wait_for_status(handle, "awaiting_approval")
            plan = await handle.query(RequestWorkflow.get_plan)
            await handle.signal(RequestWorkflow.approve, "invalid-approval-token")
            assert await handle.query(RequestWorkflow.get_status) == "awaiting_approval"

        async with Worker(
            env.client, task_queue=queue, workflows=[RequestWorkflow],
            activities=[prepare_mock_plan, verify_mock_approval, execute_mock_plan, deliver_mock_plan],
        ):
            await handle.signal(RequestWorkflow.approve, approval_token(plan, value.request_json))
            assert await handle.result() == f"simulated:{workflow_id}:{plan.digest}"
            assert await handle.query(RequestWorkflow.get_status) == "completed"
            report = await handle.query(RequestWorkflow.get_report)
            assert report.plan_digest == plan.digest
            assert report.pull_request.startswith("mock://")
            assert report.deployment_status == "healthy"


@pytest.mark.asyncio
async def test_approval_timeout_without_execution():
    workflow_id = str(uuid4())
    value = WorkflowInput(
        workflow_id=workflow_id,
        # "azure" commented out for future Azure support
        request_json=request_json("gcp", "dev"),
    )
    queue = str(uuid4())
    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with Worker(
            env.client, task_queue=queue, workflows=[RequestWorkflow],
            activities=[prepare_mock_plan, verify_mock_approval, execute_mock_plan, deliver_mock_plan],
        ):
            handle = await env.client.start_workflow(RequestWorkflow.run, value, id=workflow_id, task_queue=queue)
            assert await handle.result() == "approval_expired"


@pytest.mark.asyncio
async def test_activity_retry_and_cancellation():
    attempts = 0

    @activity.defn(name="prepare_mock_plan")
    async def flaky_plan(value: WorkflowInput):
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("temporary planner failure")
        return await prepare_mock_plan(value)

    queue = str(uuid4())
    async with await WorkflowEnvironment.start_time_skipping() as env:
        async with Worker(
            env.client, task_queue=queue, workflows=[RequestWorkflow],
            activities=[flaky_plan, verify_mock_approval, execute_mock_plan, deliver_mock_plan],
        ):
            workflow_id = str(uuid4())
            value = WorkflowInput(
                workflow_id,
                request_json("aws", "dev"),
            )
            handle = await env.client.start_workflow(RequestWorkflow.run, value, id=workflow_id, task_queue=queue)
            await wait_for_status(handle, "awaiting_approval")
            assert attempts == 2
            await handle.cancel()
            with pytest.raises(WorkflowFailureError):
                await handle.result()


@pytest.mark.asyncio
async def test_ephemeral_eod_teardown_via_signal_and_ttl():
    for use_signal in (True, False):
        workflow_id = str(uuid4())
        payload = json.dumps({
            "cloud": "both", "environment": "sandbox", "requester": "engineer@example.com",
            "ttl_hours": 8,
            "application": {"name": "investment-calculator", "repository": "https://github.com/example/investment-calculator"},
            "infrastructure": {"region": "us-east-1", "secondary_region": "us-central1", "module": "ephemeral-app"},
            "approval": {"required": True},
        })
        value = WorkflowInput(workflow_id=workflow_id, request_json=payload)
        queue = str(uuid4())
        async with await WorkflowEnvironment.start_time_skipping() as env:
            async with Worker(
                env.client, task_queue=queue, workflows=[RequestWorkflow],
                activities=[
                    prepare_mock_plan, verify_mock_approval, execute_mock_plan,
                    deliver_mock_plan, teardown_ephemeral_plan,
                ],
            ):
                handle = await env.client.start_workflow(RequestWorkflow.run, value, id=workflow_id, task_queue=queue)
                await wait_for_status(handle, "awaiting_approval")
                plan = await handle.query(RequestWorkflow.get_plan)
                await handle.signal(RequestWorkflow.approve, approval_token(plan, payload))
                await wait_for_status(handle, "running_ephemeral")
                if use_signal:
                    await handle.signal(RequestWorkflow.teardown)
                assert await handle.result() == f"destroyed:{workflow_id}"
                assert await handle.query(RequestWorkflow.get_status) == "destroyed"
