from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

RecommendedMode = Literal["single", "compare"]
RouteMode = Literal["locked", "adaptive"]
SwitchType = Literal["none", "suggest", "auto"]

DEFAULT_MIN_CONFIDENCE = 0.78
DEFAULT_COMPARE_THRESHOLD = 0.55
DEFAULT_MAX_AUTO_SWITCHES = 1


class RoutingMessage(BaseModel):
    role: Literal["user", "advisor", "system"]
    text: str
    personaSlug: str | None = None
    personaName: str | None = None


class RoutingRequest(BaseModel):
    question: str
    mode: RecommendedMode = "single"
    routeMode: RouteMode = "adaptive"
    currentPersonaSlug: str | None = None
    initialPersonaSlug: str | None = None
    switchCount: int = 0
    candidatePersonaSlugs: list[str] | None = None
    messages: list[RoutingMessage] = Field(default_factory=list)


class CandidateAdvisor(BaseModel):
    slug: str
    score: float
    reason: str


class RoutingDecision(BaseModel):
    recommendedMode: RecommendedMode
    primaryAdvisorSlug: str
    backupAdvisorSlugs: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    intent: str
    reason: str
    shouldSwitch: bool = False
    switchType: SwitchType = "none"
    candidates: list[CandidateAdvisor] = Field(default_factory=list)
