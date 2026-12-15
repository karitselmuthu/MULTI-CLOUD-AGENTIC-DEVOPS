"""Standalone mock worker for local Temporal development.

Source: https://docs.temporal.io/develop/python/workers
"""

import asyncio
import os

from temporalio.worker import Worker

from apps.api.runtime_config import connect_temporal, validate_runtime

from orchestration.temporal.activities.mock import (
    execute_mock_plan,
    prepare_mock_plan,
    teardown_ephemeral_plan,
    verify_mock_approval,
)
from orchestration.temporal.activities.delivery import deliver_mock_plan
from orchestration.temporal.workflows.request import RequestWorkflow
from apps.api.database import make_session_factory
from orchestration.temporal.dispatch import TASK_QUEUE, dispatch_once



async def main() -> None:
    validate_runtime()
    os.environ.setdefault("TEMPORAL_ADDRESS", "localhost:7233")
    client = await connect_temporal()
    sessions = make_session_factory()
    worker = Worker(
        client,
        task_queue=TASK_QUEUE,
        workflows=[RequestWorkflow],
        activities=[prepare_mock_plan, verify_mock_approval, execute_mock_plan, deliver_mock_plan, teardown_ephemeral_plan],
    )
    async with worker:
        while True:
            await dispatch_once(client, sessions)
            await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(main())
