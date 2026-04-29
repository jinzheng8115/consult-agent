from fastapi import APIRouter
from pydantic import BaseModel

from .classifier import classify_question
from .retrieval import retrieve_context

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatRequest(BaseModel):
    mode: str
    question: str
    personaSlugs: list[str]


@router.post("")
def create_chat_response(request: ChatRequest):
    classification = classify_question(request.question)
    retrieval = None
    if classification in {"fact", "mixed"}:
        retrieval = retrieve_context(request.question)

    return {
        "classification": classification,
        "usedRetrieval": retrieval is not None,
        "answer": f"[{','.join(request.personaSlugs)}] {request.question}",
    }
