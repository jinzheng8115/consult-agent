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
    source_ids: list[str] = Field(default_factory=list, max_length=12)
    source_texts: list[str] = Field(default_factory=list, max_length=8)
    best_for: list[str] = Field(default_factory=list, max_length=8)
    not_best_for: list[str] = Field(default_factory=list, max_length=8)
    categories: list[str] = Field(default_factory=list, max_length=5)

    @field_validator("name", "focus", "use_case", "notes", mode="before")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) else value

    @field_validator("source_ids")
    @classmethod
    def clean_source_ids(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        seen: set[str] = set()
        for item in value:
            candidate = str(item).strip()[:80]
            if not candidate or candidate in seen:
                continue
            cleaned.append(candidate)
            seen.add(candidate)
        return cleaned

    @field_validator("source_texts")
    @classmethod
    def clean_source_texts(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in value:
            candidate = str(item).strip()[:20000]
            if candidate:
                cleaned.append(candidate)
        return cleaned

    @field_validator("best_for", "not_best_for", "categories")
    @classmethod
    def clean_hint_list(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        seen: set[str] = set()
        for item in value:
            candidate = str(item).strip()[:80]
            if not candidate or candidate in seen:
                continue
            cleaned.append(candidate)
            seen.add(candidate)
        return cleaned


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
    warnings: list[str] = Field(default_factory=list)


class AdvisorBuildEvent(BaseModel):
    at: str
    step: str
    message: str


class AdvisorBuildResearchPreview(BaseModel):
    mode: str
    qualityTier: Literal["strong", "medium", "weak"]
    sourceCount: int
    artifacts: list[str] = Field(default_factory=list)
    plan: dict[str, object] | None = None
    score: dict[str, object] | None = None


class AdvisorBuildDarwinDimension(BaseModel):
    key: str
    label: str
    weight: int | float | None = None
    rawScore: int | float | None = None
    weightedScore: int | float | None = None
    suggestion: str | None = None


class AdvisorBuildDarwinReport(BaseModel):
    enabled: bool | None = None
    threshold: int | None = None
    provider: str | None = None
    attempted: bool | None = None
    applied: bool | None = None
    reason: str | None = None
    error: str | None = None
    before: dict[str, object] | None = None
    after: dict[str, object] | None = None
    mode: str | None = None
    overallScore: int | float | None = None
    dimensions: list[AdvisorBuildDarwinDimension] = Field(default_factory=list)
    weakestDimensions: list[AdvisorBuildDarwinDimension] = Field(default_factory=list)


class AdvisorBuildStatus(BaseModel):
    id: str
    status: AdvisorBuildState
    name: str
    slug: str
    current_step: str
    slot_summary: dict[str, object] | None = None
    distillation_summary: dict[str, object] | None = None
    error: str | None = None
    artifact_preview: str | None = None
    profile_preview: dict[str, object] | None = None
    research_preview: AdvisorBuildResearchPreview | None = None
    darwin_preview: AdvisorBuildDarwinReport | None = None
    sources: list[AdvisorBuildSource] = Field(default_factory=list)
    validation: AdvisorBuildValidation | None = None
    events: list[AdvisorBuildEvent] = Field(default_factory=list)


class AdvisorBuildPublishResponse(BaseModel):
    slug: str
    detail_url: str
    source_path: str
