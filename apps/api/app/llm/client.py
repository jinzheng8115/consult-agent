import os
from dataclasses import dataclass

from .schemas import ChatMessage, LlmResult, LlmUsage


@dataclass(slots=True)
class StubLlmClient:
    model: str = "stub-advisor-v1"

    def generate(self, messages: list[ChatMessage]) -> LlmResult:
        user_question = next(
            (message["content"] for message in reversed(messages) if message["role"] == "user"),
            "",
        )
        system_context = next(
            (message["content"] for message in messages if message["role"] == "system"),
            "",
        )
        persona_line = system_context.splitlines()[0] if system_context else "Advisor"

        answer = (
            f"{persona_line}\n"
            f"Question: {user_question}\n"
            "This is a stub advisor response until a live provider is configured."
        )
        usage = LlmUsage(promptTokens=0, completionTokens=0, totalTokens=0)
        return LlmResult(
            model=self.model,
            answer=answer,
            usage=usage,
            finishReason="stop",
        )


def create_llm_client() -> StubLlmClient:
    provider = os.getenv("LLM_PROVIDER", "stub")
    model = os.getenv("LLM_MODEL", "stub-advisor-v1")
    if provider != "stub":
        raise ValueError(
            "Only the stub LLM provider is configured in this repository. "
            "Set LLM_PROVIDER=stub or extend app.llm.client with a live provider."
        )
    return StubLlmClient(model=model)
