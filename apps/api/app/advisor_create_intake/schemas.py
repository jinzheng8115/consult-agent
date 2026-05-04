from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


CandidateType = Literal["persona_direction", "theme_direction", "advisor_direction"]
CandidateRank = Literal["primary", "alternative"]
CreationType = Literal["persona", "direction"]
GenerationSource = Literal["llm", "template_fallback"]
IntakeMode = Literal["direct_build", "candidate_choice"]


def _strip(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


class AdvisorCreatePrefill(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    focus: str | None = Field(default=None, max_length=240)
    useCase: str | None = Field(default=None, max_length=240)
    categories: list[str] = Field(default_factory=list, max_length=5)
    bestFor: list[str] = Field(default_factory=list, max_length=8)
    notBestFor: list[str] = Field(default_factory=list, max_length=8)
    notes: str | None = Field(default=None, max_length=2000)


class AdvisorCreateCandidate(BaseModel):
    key: str
    name: str
    candidateType: CandidateType
    candidateRank: CandidateRank = "alternative"
    generationSource: GenerationSource = "template_fallback"
    coreLens: str = Field(min_length=1)
    whyFit: str = Field(min_length=1)
    limitations: str = Field(min_length=1)
    prefill: AdvisorCreatePrefill


class AdvisorCreateIntakeRequest(BaseModel):
    query: str = Field(min_length=1, max_length=300)
    creationType: CreationType
    useCase: str | None = Field(default=None, max_length=240)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("query", "useCase", "notes", mode="before")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return _strip(value)


class AdvisorCreateIntakeResponse(BaseModel):
    mode: IntakeMode
    normalizedQuery: str | None = None
    normalizedNeed: str | None = None
    prefill: AdvisorCreatePrefill | None = None
    candidates: list[AdvisorCreateCandidate] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_mode_shape(self) -> "AdvisorCreateIntakeResponse":
        if self.mode == "candidate_choice":
            if not self.candidates:
                raise ValueError("candidate_choice responses require at least one candidate")
            if self.prefill is not None:
                raise ValueError("candidate_choice responses must not include prefill")
            for index, candidate in enumerate(self.candidates):
                candidate.candidateRank = "primary" if index == 0 else "alternative"
            return self

        if self.mode == "direct_build":
            if self.prefill is None:
                raise ValueError("direct_build responses require prefill")
            if self.candidates:
                raise ValueError("direct_build responses must not include candidates")
            if self.normalizedNeed is not None:
                raise ValueError("direct_build responses must not include normalizedNeed")
            return self

        return self
