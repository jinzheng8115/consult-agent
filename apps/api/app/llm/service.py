import json

from pydantic import BaseModel

from .client import create_llm_client, get_setting
from .schemas import ChatMessage, LlmResult


class RouterDecision(BaseModel):
    action: str
    target_persona_slug: str | None = None
    reason: str | None = None
    confidence: float | None = None


class FollowUpSuggestionPayload(BaseModel):
    suggestions: list[str]


def _clean_suggestion(text: str) -> str:
    return text.strip().strip("-").strip().strip('"').strip("'").strip()


def _parse_follow_up_suggestions(text: str) -> list[str]:
    candidate = text.strip()
    if not candidate:
        return []

    start = candidate.find("{")
    end = candidate.rfind("}")
    if start >= 0 and end > start:
        try:
            payload = json.loads(candidate[start : end + 1])
            parsed = FollowUpSuggestionPayload.model_validate(payload)
            return [
                cleaned
                for suggestion in parsed.suggestions
                if (cleaned := _clean_suggestion(suggestion))
            ][:2]
        except Exception:
            pass

    suggestions: list[str] = []
    for line in candidate.splitlines():
        cleaned = _clean_suggestion(line.lstrip("0123456789.、)） "))
        if cleaned:
            suggestions.append(cleaned)
        if len(suggestions) >= 2:
            break
    return suggestions


def build_follow_up_messages(
    advisor_name: str,
    advisor_summary: str,
    question: str,
    recent_messages: list[dict[str, str]],
) -> list[ChatMessage]:
    recent_lines = [
        f'- {message["role"]}: {message["text"]}'
        for message in recent_messages[-6:]
        if message.get("text")
    ]
    system_prompt = "\n".join(
        [
            "You generate follow-up question chips for a Chinese advisor chat app.",
            "Return strict JSON only, without markdown fences.",
            'JSON schema: {"suggestions":["短问题1","短问题2"]}',
            "Generate exactly 2 suggestions.",
            "Each suggestion must be in Simplified Chinese, natural, specific to the user's latest question, and under 32 Chinese characters when possible.",
            "Do not repeat generic wording. Do not mention that you are an AI.",
            f"Advisor name: {advisor_name}",
            f"Advisor summary: {advisor_summary}",
            "Recent conversation:",
            *(recent_lines or ["- user: (none)"]),
        ]
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"最新用户问题：{question}"},
    ]


def generate_follow_up_suggestions(
    advisor_name: str,
    advisor_summary: str,
    question: str,
    recent_messages: list[dict[str, str]],
) -> list[str]:
    provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()
    if provider == "stub":
        return []

    model_override = get_setting("FOLLOW_UP_SUGGESTIONS_MODEL")
    client = create_llm_client(model_override=model_override or None)
    result = client.generate(
        build_follow_up_messages(
            advisor_name=advisor_name,
            advisor_summary=advisor_summary,
            question=question,
            recent_messages=recent_messages,
        )
    )
    return _parse_follow_up_suggestions(result.answer)


def build_chat_messages(
    persona_name: str,
    persona_summary: str,
    question: str,
    retrieval_summary: str | None,
) -> list[ChatMessage]:
    system_lines = [
        f"You are {persona_name}.",
        f"Persona summary: {persona_summary}",
        "Reply in Simplified Chinese.",
        "Answer like a thoughtful advisor in a chat app: natural, direct, warm, and easy to follow.",
        "Start with one short sentence that directly responds to the user's concern.",
        "Then continue with 2 to 4 short paragraphs or short bullet points.",
        "Each paragraph should be 1 to 2 sentences only.",
        "Prefer practical phrasing like '先…再…最后…' when giving advice.",
        "Do not write essays, do not use markdown headings, and do not use bold markers or long lists.",
        "Keep clear judgment and stay within known context.",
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


def build_router_messages(
    current_persona_slug: str,
    route_mode: str,
    question: str,
    personas: list[dict[str, str]],
    recent_messages: list[dict[str, str]],
) -> list[ChatMessage]:
    persona_lines = [
        f'- slug: {persona["slug"]}; name: {persona["name"]}; summary: {persona["summary"]}'
        for persona in personas
    ]
    recent_lines = [
        f'- {message["role"]}: {message["text"]}'
        for message in recent_messages[-6:]
        if message.get("text")
    ]
    system_prompt = "\n".join(
        [
            "You are a routing assistant for a Chinese advisor chat product.",
            "Decide whether the current conversation should stay with the current advisor or switch to a better advisor.",
            "If route_mode is locked, never auto switch. You may only suggest.",
            "Return strict JSON only, without markdown fences.",
            'JSON schema: {"action":"stay|switch|suggest","target_persona_slug":string|null,"reason":string,"confidence":0.0-1.0}',
            "Keep reason short, natural, and in Simplified Chinese.",
            "Only return switch/suggest when confidence is high.",
            f"Current advisor slug: {current_persona_slug}",
            f"Route mode: {route_mode}",
            "Available advisors:",
            *persona_lines,
            "Recent conversation:",
            *(recent_lines or ["- user: (none)"]),
        ]
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"最新用户问题：{question}"},
    ]


def _parse_router_decision(text: str) -> RouterDecision | None:
    candidate = text.strip()
    if not candidate:
        return None
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start >= 0 and end > start:
        candidate = candidate[start : end + 1]
    try:
        payload = json.loads(candidate)
    except json.JSONDecodeError:
        return None
    try:
        decision = RouterDecision.model_validate(payload)
    except Exception:
        return None
    if decision.action not in {"stay", "switch", "suggest"}:
        return None
    if decision.confidence is not None and not (0 <= decision.confidence <= 1):
        return None
    return decision


def generate_route_decision(
    current_persona_slug: str,
    route_mode: str,
    question: str,
    personas: list[dict[str, str]],
    recent_messages: list[dict[str, str]],
) -> RouterDecision | None:
    enabled = (get_setting("LLM_ROUTER_ENABLED", "true") or "true").lower()
    provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()
    if enabled not in {"1", "true", "yes", "on"} or provider == "stub":
        return None

    model_override = get_setting("LLM_ROUTER_MODEL")
    min_confidence = float(get_setting("LLM_ROUTER_MIN_CONFIDENCE", "0.72") or "0.72")
    client = create_llm_client(model_override=model_override or None)
    result = client.generate(
        build_router_messages(
            current_persona_slug=current_persona_slug,
            route_mode=route_mode,
            question=question,
            personas=personas,
            recent_messages=recent_messages,
        )
    )
    decision = _parse_router_decision(result.answer)
    if decision is None:
        return None
    if decision.action in {"switch", "suggest"} and (decision.confidence or 0) < min_confidence:
        return None
    return decision
