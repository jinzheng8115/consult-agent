from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, field_validator


AdvisorBuildState = Literal["queued", "running", "needs_review", "failed", "published"]


class AdvisorBuildCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    focus: str | None = Field(default=None, max_length=240)
    use_case: str | None = Field(default=None, max_length=240)
    notes: str | None = Field(default=None, max_length=2000)
    reference_urls: list[HttpUrl] = Field(default_factory=list, max_length=5)

    @field_validator("name", "focus", "use_case", "notes")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) else value


class AdvisorBuildCreateResponse(BaseModel):
    id: str
    status: AdvisorBuildState
    slug: str


class AdvisorBuildSource(BaseModel):
    url: str
    title: str | None = None
    summary: str
    status: Literal["ok", "failed"]


class AdvisorBuildValidation(BaseModel):
    ok: bool
    errors: list[str] = Field(default_factory=list)


class AdvisorBuildEvent(BaseModel):
    at: str
    step: str
    message: str


class AdvisorBuildStatus(BaseModel):
    id: str
    status: AdvisorBuildState
    name: str
    slug: str
    current_step: str
    error: str | None = None
    artifact_preview: str | None = None
    profile_preview: dict[str, object] | None = None
    sources: list[AdvisorBuildSource] = Field(default_factory=list)
    validation: AdvisorBuildValidation | None = None
    events: list[AdvisorBuildEvent] = Field(default_factory=list)


class AdvisorBuildPublishResponse(BaseModel):
    slug: str
    detail_url: str
    source_path: str
