from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.advisor_router.schemas import RoutingMessage
from app.advisor_router.service import route_advisor
from app.llm.schemas import LlmUsage
from app.llm.service import generate_advisor_answer, generate_follow_up_suggestions
from app.personas.service import PersonaSummary, get_persona, list_personas

from .classifier import ChatClassification, classify_question
from .retrieval import RetrievalPayload, retrieve_context

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    mode: Literal["single_persona", "multi_persona"]
    question: str
    personaSlugs: list[str] = Field(min_length=1)
    sessionContext: "ChatSessionContext | None" = None


class ChatSessionContextMessage(BaseModel):
    role: Literal["user", "advisor", "system"]
    text: str
    personaSlug: str | None = None
    personaName: str | None = None


class ChatSessionContext(BaseModel):
    routeMode: Literal["locked", "adaptive"] = "adaptive"
    currentPersonaSlug: str
    initialPersonaSlug: str
    switchCount: int = 0
    messages: list[ChatSessionContextMessage] = Field(default_factory=list)


class ChatResponse(BaseModel):
    classification: ChatClassification
    usedRetrieval: bool
    answer: str
    retrieval: RetrievalPayload | None
    model: str
    usage: LlmUsage
    activePersonaSlug: str
    activePersonaName: str
    personaSwitched: bool
    switchReason: str | None
    suggestedPersonaSlug: str | None
    suggestedPersonaName: str | None
    suggestionReason: str | None


class FollowUpMessage(BaseModel):
    role: Literal["user", "advisor", "system"]
    text: str


class FollowUpSuggestionsRequest(BaseModel):
    question: str = Field(min_length=1)
    advisorName: str
    advisorSummary: str = ""
    messages: list[FollowUpMessage] = Field(default_factory=list)


class FollowUpSuggestionsResponse(BaseModel):
    suggestions: list[str]


def _slug_to_persona_name(slug: str) -> str:
    return " ".join(part.capitalize() for part in slug.split("-"))


def _route_persona(
    request: ChatRequest, personas: list[PersonaSummary]
) -> tuple[str, bool, str | None, str | None, str | None]:
    context = request.sessionContext
    current_slug = context.currentPersonaSlug if context else request.personaSlugs[0]
    if context is None:
        return current_slug, False, None, None, None

    decision = route_advisor(
        question=request.question,
        mode="single",
        route_mode=context.routeMode,
        current_persona_slug=current_slug,
        initial_persona_slug=context.initialPersonaSlug,
        switch_count=context.switchCount,
        candidate_persona_slugs=[persona.slug for persona in personas],
        messages=[
            RoutingMessage(
                role=item.role,
                text=item.text,
                personaSlug=item.personaSlug,
                personaName=item.personaName,
            )
            for item in context.messages
        ],
    )

    if decision.primaryAdvisorSlug == current_slug:
        return current_slug, False, None, None, None

    if decision.switchType == "suggest":
        return (
            current_slug,
            False,
            None,
            decision.primaryAdvisorSlug,
            decision.reason,
        )

    if decision.switchType == "auto" and decision.shouldSwitch:
        return decision.primaryAdvisorSlug, True, decision.reason, None, None

    return current_slug, False, None, None, None


@router.post("/follow-ups", response_model=FollowUpSuggestionsResponse)
def create_follow_up_suggestions(
    request: FollowUpSuggestionsRequest,
) -> FollowUpSuggestionsResponse:
    try:
        suggestions = generate_follow_up_suggestions(
            advisor_name=request.advisorName,
            advisor_summary=request.advisorSummary,
            question=request.question,
            recent_messages=[
                {"role": message.role, "text": message.text}
                for message in request.messages
            ],
        )
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return FollowUpSuggestionsResponse(suggestions=suggestions[:2])


@router.post("", response_model=ChatResponse)
def create_chat_response(request: ChatRequest) -> ChatResponse:
    classification = classify_question(request.question)
    retrieval: RetrievalPayload | None = None
    if classification in {"fact", "mixed"}:
        retrieval = retrieve_context(request.question)

    personas = list_personas()
    (
        persona_slug,
        persona_switched,
        switch_reason,
        suggested_persona_slug,
        suggestion_reason,
    ) = _route_persona(request, personas)
    persona = get_persona(persona_slug)
    suggested_persona = get_persona(suggested_persona_slug) if suggested_persona_slug else None
    try:
        llm_result = generate_advisor_answer(
            persona_name=persona.name if persona else _slug_to_persona_name(persona_slug),
            persona_summary=(
                persona.summary if persona else "Advisor profile loaded from skill runtime."
            ),
            question=request.question,
            retrieval_summary=retrieval.summary if retrieval else None,
        )
    except ValueError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return ChatResponse(
        classification=classification,
        usedRetrieval=retrieval is not None,
        answer=llm_result.answer,
        retrieval=retrieval,
        model=llm_result.model,
        usage=llm_result.usage,
        activePersonaSlug=persona_slug,
        activePersonaName=persona.name if persona else _slug_to_persona_name(persona_slug),
        personaSwitched=persona_switched,
        switchReason=switch_reason,
        suggestedPersonaSlug=suggested_persona_slug,
        suggestedPersonaName=(
            suggested_persona.name
            if suggested_persona
            else _slug_to_persona_name(suggested_persona_slug)
            if suggested_persona_slug
            else None
        ),
        suggestionReason=suggestion_reason,
    )
