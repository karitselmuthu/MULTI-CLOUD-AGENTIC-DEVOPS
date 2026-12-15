"""Week 1 request and response contracts.

Sources: https://fastapi.tiangolo.com/tutorial/body/
         https://pydantic.dev/docs/validation/latest/concepts/fields/
"""

from datetime import datetime
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Cloud(StrEnum):
    AWS = "aws"
    GCP = "gcp"
    BOTH = "both"
    # AZURE = "azure"  # Commented out for future Azure support


class Environment(StrEnum):
    SANDBOX = "sandbox"
    DEV = "dev"
    STAGING = "staging"
    PROD = "prod"


class Application(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=63, pattern=r"^[a-z][a-z0-9-]*[a-z0-9]$")
    repository: str = Field(min_length=1, max_length=256)


class Infrastructure(BaseModel):
    model_config = ConfigDict(extra="forbid")

    region: str = Field(min_length=2, max_length=64)
    module: str = Field(min_length=1, max_length=128)
    secondary_region: str | None = Field(default=None, min_length=2, max_length=64)


class ApprovalIntent(BaseModel):
    model_config = ConfigDict(extra="forbid")

    required: Literal[True]
    change_record: str | None = Field(default=None, max_length=128)


class RequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cloud: Cloud
    environment: Environment
    requester: str = Field(min_length=3, max_length=128)
    cost_center: str | None = Field(default=None, min_length=2, max_length=64)
    description: str | None = Field(default=None, max_length=2000)
    ttl_hours: int | None = Field(default=None, ge=1, le=24)
    application: Application
    infrastructure: Infrastructure
    approval: ApprovalIntent

    @field_validator("requester")
    @classmethod
    def requester_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("requester must not be blank")
        return value

    @field_validator("description")
    @classmethod
    def description_is_plain_text(cls, value: str | None) -> str | None:
        if value is not None and ("<" in value or ">" in value):
            raise ValueError("description must be plain text without HTML")
        return value


class WorkflowResponse(BaseModel):
    id: UUID
    status: Literal[
        "received", "queued", "planning", "awaiting_approval",
        "executing", "delivering", "completed", "approval_expired",
        "running_ephemeral", "tearing_down", "destroyed",
    ]
    cloud: Cloud
    environment: Environment
    created_at: datetime
    request_digest: str
    plan_digest: str | None = None


class ApprovalSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")

    signed_approval: str = Field(min_length=1, max_length=4096)


class HealthResponse(BaseModel):
    status: Literal["ok"]
