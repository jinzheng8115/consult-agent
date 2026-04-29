from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.llm.schemas import LlmUsage
from app.llm.service import generate_advisor_answer
from app.personas.service import get_persona

from .classifier import ChatClassification, classify_question
from .retrieval import RetrievalPayload, retrieve_context

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    mode: Literal["single_persona", "multi_persona"]
    question: str
    personaSlugs: list[str] = Field(min_length=1)


class ChatResponse(BaseModel):
    classification: ChatClassification
    usedRetrieval: bool
    answer: str
    retrieval: RetrievalPayload | None
    model: str
    usage: LlmUsage


def _slug_to_persona_name(slug: str) -> str:
    return " ".join(part.capitalize() for part in slug.split("-"))


@router.post("", response_model=ChatResponse)
def create_chat_response(request: ChatRequest) -> ChatResponse:
    classification = classify_question(request.question)
    retrieval: RetrievalPayload | None = None
    if classification in {"fact", "mixed"}:
        retrieval = retrieve_context(request.question)

    persona_slug = request.personaSlugs[0]
    persona = get_persona(persona_slug)
    llm_result = generate_advisor_answer(
        persona_name=persona.name if persona else _slug_to_persona_name(persona_slug),
        persona_summary=(
            persona.summary if persona else "Advisor profile loaded from skill runtime."
        ),
        question=request.question,
        retrieval_summary=retrieval.summary if retrieval else None,
    )

    return ChatResponse(
        classification=classification,
        usedRetrieval=retrieval is not None,
        answer=llm_result.answer,
        retrieval=retrieval,
        model=llm_result.model,
        usage=llm_result.usage,
    )
