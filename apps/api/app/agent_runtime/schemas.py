from __future__ import annotations

from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel, Field


RuntimeStatus = Literal["queued", "running", "needs_review", "failed", "published"]


class RuntimeEvent(BaseModel):
    at: str
    step: str
    message: str


class RuntimeJob(BaseModel):
    id: str
    status: RuntimeStatus
    name: str
    slug: str
    current_step: str
    error: str | None = None
    request: dict[str, object] = Field(default_factory=dict)
    created_at: str
    updated_at: str


class RuntimeContext(BaseModel):
    build_id: str
    job: RuntimeJob
    model_config = {"arbitrary_types_allowed": True}


RuntimeStepHandler = Callable[[RuntimeContext], None]


class RuntimeStep(BaseModel):
    name: str
    handler: RuntimeStepHandler
    model_config = {"arbitrary_types_allowed": True}
