from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, Field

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


@router.post("", response_model=ChatResponse)
def create_chat_response(request: ChatRequest) -> ChatResponse:
    classification = classify_question(request.question)
    retrieval: RetrievalPayload | None = None
    if classification in {"fact", "mixed"}:
        retrieval = retrieve_context(request.question)

    return ChatResponse(
        classification=classification,
        usedRetrieval=retrieval is not None,
        answer="This is a placeholder chat response.",
        retrieval=retrieval,
    )
