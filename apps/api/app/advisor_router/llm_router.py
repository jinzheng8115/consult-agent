from __future__ import annotations

import json
from json import JSONDecodeError

from pydantic import ValidationError

from app.advisor_router.profiles import AdvisorRouterProfile
from app.advisor_router.schemas import CandidateAdvisor, RoutingDecision, RoutingMessage
from app.llm.client import create_llm_client


def _join(values: list[str]) -> str:
    return "、".join(values) if values else "无"


def parse_llm_routing_decision(text: str) -> RoutingDecision | None:
    content = text.strip()
    if not content:
        return None

    try:
        payload = json.loads(content)
    except JSONDecodeError:
        return None

    try:
        return RoutingDecision.model_validate(payload)
    except ValidationError:
        return None


def build_llm_router_prompt(
    question: str,
    candidates: list[CandidateAdvisor],
    profiles: list[AdvisorRouterProfile],
    recent_messages: list[RoutingMessage] | None,
) -> list[dict[str, str]]:
    profiles_by_slug = {profile.slug: profile for profile in profiles}
    candidate_lines: list[str] = []
    for candidate in candidates:
        profile = profiles_by_slug.get(candidate.slug)
        if not profile:
            continue

        candidate_lines.append(
            "- "
            f"slug={candidate.slug}; "
            f"displayName={profile.name}; "
            f"routerSummary={profile.routerSummary}; "
            f"expertise={_join(profile.expertise)}; "
            f"categories={_join(profile.categories)}; "
            f"bestFor={_join(profile.bestFor)}; "
            f"notBestFor={_join(profile.notBestFor)}; "
            f"routingKeywords={_join(profile.routingKeywords)}; "
            f"conversationStarters={_join(profile.conversationStarters)}; "
            f"retrieval_score={candidate.score}"
        )

    history_lines: list[str] = []
    for message in (recent_messages or [])[-6:]:
        persona = f" @{message.personaSlug}" if message.personaSlug else ""
        history_lines.append(f"- {message.role}{persona}: {message.text}")

    strict_schema = (
        '{"recommendedMode":"single|compare",'
        '"primaryAdvisorSlug":"候选slug",'
        '"backupAdvisorSlugs":["候选slug"],'
        '"confidence":0.0,'
        '"intent":"简短意图",'
        '"reason":"中文理由",'
        '"shouldSwitch":false,'
        '"switchType":"none|suggest|auto"}'
    )

    system_content = "\n".join(
        [
            "你是 AI Consult Agent 的语义顾问路由器，只能在给定候选顾问中选择。",
            "根据用户问题、最近对话和检索分数，判断最适合回答的顾问。",
            "必须输出严格 JSON，不要 Markdown，不要解释，不要额外字段。",
            f"JSON schema: {strict_schema}",
            "规则：primaryAdvisorSlug 必须来自候选；backupAdvisorSlugs 最多 2 个且不能包含 primary；confidence 在 0 到 1 之间。",
        ]
    )
    user_content = "\n".join(
        [
            f"用户问题：{question}",
            "",
            "候选顾问：",
            "\n".join(candidate_lines) if candidate_lines else "- 无",
            "",
            "最近对话（最多 6 条）：",
            "\n".join(history_lines) if history_lines else "- 无",
            "",
            "请返回严格 JSON。",
        ]
    )

    return [
        {"role": "system", "content": system_content},
        {"role": "user", "content": user_content},
    ]


def route_with_llm(
    question: str,
    candidates: list[CandidateAdvisor],
    profiles: list[AdvisorRouterProfile],
    recent_messages: list[RoutingMessage] | None = None,
    model_override: str | None = None,
) -> RoutingDecision | None:
    prompt = build_llm_router_prompt(
        question=question,
        candidates=candidates,
        profiles=profiles,
        recent_messages=recent_messages,
    )
    client = create_llm_client(model_override=model_override)
    result = client.generate(prompt)
    return parse_llm_routing_decision(result.answer)
