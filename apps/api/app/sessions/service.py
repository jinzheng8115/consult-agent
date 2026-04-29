from pydantic import BaseModel


class SessionSummary(BaseModel):
    id: str
    title: str
    updatedAt: str


class SessionListResponse(BaseModel):
    items: list[SessionSummary]


def list_sessions() -> list[SessionSummary]:
    return [
        SessionSummary(
            id="sess_1",
            title="OpenAI vs Anthropic",
            updatedAt="2026-04-29T00:00:00Z",
        )
    ]
