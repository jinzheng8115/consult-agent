from __future__ import annotations

import re
from collections.abc import Iterable

from app.advisor_router.profiles import AdvisorRouterProfile, list_advisor_profiles
from app.advisor_router.schemas import CandidateAdvisor

FIELD_WEIGHTS = {
    "routingKeywords": 5.5,
    "bestFor": 5.0,
    "expertise": 4.0,
    "categories": 3.0,
    "exampleQuestions": 3.5,
    "conversationStarters": 3.0,
    "routerSummary": 2.0,
}

_PUNCTUATION_RE = re.compile(r"[\s,，.。!！?？:：;；、\"'“”‘’（）()\[\]【】{}<>《》]+")
_LATIN_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9+#.-]*")
_CJK_TOKEN_RE = re.compile(r"[\u4e00-\u9fff]{2,}")
_STOP_TOKENS = {
    "不同",
    "什么",
    "判断",
    "应该",
    "怎么",
    "怎样",
    "是否",
    "哪些",
    "如何",
    "该怎",
    "当前",
    "现在",
    "问题",
    "选择",
    "角度",
    "路线",
}


def _normalize(text: str) -> str:
    return _PUNCTUATION_RE.sub("", text.lower())


def _values(value: object) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value]
    if isinstance(value, Iterable):
        return [str(item) for item in value if str(item)]
    return [str(value)]


def _tokens(text: str) -> set[str]:
    normalized = text.lower()
    tokens = set(_LATIN_TOKEN_RE.findall(normalized))
    for chunk in _CJK_TOKEN_RE.findall(normalized):
        tokens.update(chunk[index : index + 2] for index in range(len(chunk) - 1))
        tokens.update(chunk[index : index + 3] for index in range(len(chunk) - 2))
    return {
        token
        for token in tokens
        if len(token) >= 2
        and token not in _STOP_TOKENS
        and not any(stop_token in token for stop_token in _STOP_TOKENS)
    }


def _matched_term(question: str, value: str) -> str | None:
    normalized_question = _normalize(question)
    normalized_value = _normalize(value)
    if not normalized_question or not normalized_value:
        return None
    if normalized_value in normalized_question:
        return value

    value_tokens = sorted(_tokens(value), key=lambda token: (-len(token), token))
    for token in value_tokens:
        if token in normalized_question:
            return token
    return None


def _score_profile(question: str, profile: AdvisorRouterProfile) -> tuple[float, list[str]]:
    score = 0.0
    reasons: list[str] = []
    seen_reasons: set[str] = set()

    field_labels = {
        "routingKeywords": "路由关键词",
        "bestFor": "适用场景",
        "expertise": "专业领域",
        "categories": "顾问分类",
        "exampleQuestions": "相似问题",
        "conversationStarters": "推荐开场",
        "routerSummary": "顾问摘要",
    }

    for field_name, weight in FIELD_WEIGHTS.items():
        values = _values(getattr(profile, field_name, None))
        for value in values:
            matched = _matched_term(question, value)
            if not matched:
                continue

            score += weight
            reason = f"命中{field_labels[field_name]}：{matched}"
            if reason not in seen_reasons:
                reasons.append(reason)
                seen_reasons.add(reason)

    for value in _values(getattr(profile, "notBestFor", None)):
        matched = _matched_term(question, value)
        if not matched:
            continue
        score -= 100.0
        reason = f"命中不适合场景：{matched}"
        if reason not in seen_reasons:
            reasons.append(reason)
            seen_reasons.add(reason)

    question_tokens = _tokens(question)
    summary_tokens = _tokens(profile.routerSummary)
    light_matches = sorted(
        question_tokens & summary_tokens,
        key=lambda token: (-len(token), token),
    )
    for token in light_matches[:2]:
        score += 0.75
        reason = f"摘要轻匹配：{token}"
        if reason not in seen_reasons:
            reasons.append(reason)
            seen_reasons.add(reason)

    return score, reasons


def retrieve_candidates(
    question: str,
    limit: int = 5,
    allowed_slugs: list[str] | None = None,
) -> list[CandidateAdvisor]:
    allowed = set(allowed_slugs) if allowed_slugs is not None else None
    candidates: list[CandidateAdvisor] = []

    for profile in list_advisor_profiles():
        if allowed is not None and profile.slug not in allowed:
            continue

        score, reasons = _score_profile(question, profile)
        candidates.append(
            CandidateAdvisor(
                slug=profile.slug,
                score=round(score, 2),
                reason="；".join(reasons) if reasons else "通用候选顾问",
            )
        )

    candidates.sort(key=lambda item: (-item.score, item.slug))
    return candidates[:limit]
