from typing import Literal, TypedDict

from pydantic import BaseModel


class ChatMessage(TypedDict):
    role: Literal["system", "user", "assistant"]
    content: str


class LlmUsage(BaseModel):
    promptTokens: int
    completionTokens: int
    totalTokens: int


class LlmResult(BaseModel):
    model: str
    answer: str
    usage: LlmUsage
    finishReason: str
