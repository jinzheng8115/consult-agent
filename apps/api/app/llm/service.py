from .client import create_llm_client
from .schemas import ChatMessage, LlmResult


def build_chat_messages(
    persona_name: str,
    persona_summary: str,
    question: str,
    retrieval_summary: str | None,
) -> list[ChatMessage]:
    system_lines = [
        f"You are {persona_name}.",
        f"Persona summary: {persona_summary}",
        "Answer with clear judgment and stay within known context.",
    ]
    if retrieval_summary:
        system_lines.append(f"Latest factual context: {retrieval_summary}")

    return [
        {
            "role": "system",
            "content": "\n".join(system_lines),
        },
        {
            "role": "user",
            "content": question,
        },
    ]


def generate_advisor_answer(
    persona_name: str,
    persona_summary: str,
    question: str,
    retrieval_summary: str | None,
) -> LlmResult:
    messages = build_chat_messages(
        persona_name=persona_name,
        persona_summary=persona_summary,
        question=question,
        retrieval_summary=retrieval_summary,
    )
    client = create_llm_client()
    return client.generate(messages)
