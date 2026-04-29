from pydantic import BaseModel


class RetrievalPayload(BaseModel):
    summary: str
    sources: list[str]


def retrieve_context(question: str) -> RetrievalPayload:
    return RetrievalPayload(
        summary=f"Retrieved context for: {question}",
        sources=[],
    )
