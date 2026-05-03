from __future__ import annotations


DEFAULT_NOT_BEST_FOR = ["法律意见", "医疗诊断", "实时政策查询"]


def clean_string_list(
    value: object,
    *,
    limit: int,
    item_limit: int = 80,
) -> list[str]:
    if isinstance(value, str):
        items = [value]
    elif isinstance(value, list):
        items = value
    else:
        return []

    cleaned: list[str] = []
    seen: set[str] = set()
    for item in items:
        candidate = str(item).strip()[:item_limit]
        if not candidate or candidate in seen:
            continue
        cleaned.append(candidate)
        seen.add(candidate)
        if len(cleaned) >= limit:
            break
    return cleaned


def merge_string_lists(
    *values: object,
    limit: int,
    item_limit: int = 80,
) -> list[str]:
    merged: list[str] = []
    seen: set[str] = set()
    for value in values:
        for item in clean_string_list(value, limit=limit, item_limit=item_limit):
            if item in seen:
                continue
            merged.append(item)
            seen.add(item)
            if len(merged) >= limit:
                return merged
    return merged


def research_signal_list(
    research_signals: dict[str, object] | None,
    key: str,
    *,
    limit: int,
    item_limit: int = 80,
) -> list[str]:
    if not isinstance(research_signals, dict):
        return []
    return clean_string_list(
        research_signals.get(key),
        limit=limit,
        item_limit=item_limit,
    )


def research_warning_list(
    research_score: dict[str, object] | None,
    *,
    limit: int,
    item_limit: int = 160,
) -> list[str]:
    if not isinstance(research_score, dict):
        return []
    return clean_string_list(
        research_score.get("warnings"),
        limit=limit,
        item_limit=item_limit,
    )


def fallback_profile(
    request_payload: dict[str, object],
    research_signals: dict[str, object] | None = None,
    research_score: dict[str, object] | None = None,
) -> dict[str, object]:
    name = str(request_payload.get("name") or "自建顾问")
    focus = str(request_payload.get("focus") or "问题分析、决策建议和行动拆解")
    use_case = str(request_payload.get("use_case") or "帮助用户把问题想清楚并形成下一步行动")
    persona_summary = str(
        (research_signals or {}).get("personaSummary") or ""
    ).strip()
    overall_tier = str((research_score or {}).get("overallTier") or "").strip()
    categories = merge_string_lists(
        request_payload.get("categories"),
        research_signal_list(research_signals, "domainTags", limit=5),
        limit=5,
    )
    if not categories:
        categories = ["更多视角"]
    best_for = merge_string_lists(
        request_payload.get("best_for"),
        research_signal_list(research_signals, "bestForHints", limit=6),
        limit=8,
    )
    if not best_for:
        best_for = clean_string_list(
            [focus, use_case, f"{name}相关问题分析"],
            limit=8,
        )
    not_best_for = merge_string_lists(
        request_payload.get("not_best_for"),
        research_signal_list(research_signals, "notBestForHints", limit=6),
        limit=8,
    )
    if not not_best_for:
        not_best_for = DEFAULT_NOT_BEST_FOR.copy()

    signal_keywords = merge_string_lists(
        research_signal_list(research_signals, "routingKeywordHints", limit=6),
        research_signal_list(research_signals, "signatureBeliefs", limit=6),
        research_signal_list(research_signals, "decisionPatterns", limit=5),
        research_signal_list(research_signals, "notableCases", limit=4),
        limit=10,
    )
    routing_keywords = clean_string_list(
        [name, focus, use_case, *signal_keywords, *categories, *best_for],
        limit=12,
    )
    conversation_starters = merge_string_lists(
        research_signal_list(
            research_signals,
            "conversationStarterHints",
            limit=2,
            item_limit=160,
        ),
        [
            f"如果按{belief}来判断，这件事我该怎么推进？"
            for belief in research_signal_list(research_signals, "signatureBeliefs", limit=2)
        ],
        [
            f"请用{name}的视角帮我分析这个问题。",
            f"如果从{focus}出发，我下一步该怎么做？",
        ],
        limit=4,
        item_limit=160,
    )
    router_summary = (
        f"适合围绕{name}相关主题，结合{persona_summary}提供{focus}方面的建议。"
        if persona_summary
        else f"适合围绕{name}相关主题，提供{focus}方面的建议。"
    )
    if overall_tier:
        router_summary = f"{router_summary} 当前研究质量层级：{overall_tier}。"
    profile: dict[str, object] = {
        "routerSummary": router_summary,
        "expertise": [item for item in [focus, use_case, "思维顾问"] if item][:4],
        "exampleQuestions": conversation_starters.copy(),
        "categories": categories,
        "bestFor": best_for,
        "notBestFor": not_best_for,
        "routingKeywords": routing_keywords,
        "conversationStarters": conversation_starters,
        "qualityWarnings": [],
    }
    profile["qualityWarnings"] = build_quality_warnings(
        profile,
        request_payload,
        research_signals=research_signals,
        research_score=research_score,
    )
    return profile


def normalize_profile(
    payload: object,
    request_payload: dict[str, object],
    research_signals: dict[str, object] | None = None,
    research_score: dict[str, object] | None = None,
) -> dict[str, object]:
    fallback = fallback_profile(request_payload, research_signals, research_score)
    if not isinstance(payload, dict):
        return fallback

    router_summary = str(payload.get("routerSummary") or fallback["routerSummary"]).strip()
    expertise = clean_string_list(payload.get("expertise"), limit=6)
    questions = clean_string_list(payload.get("exampleQuestions"), limit=4)
    categories = merge_string_lists(
        request_payload.get("categories"),
        payload.get("categories"),
        fallback["categories"],
        limit=5,
    )
    best_for = merge_string_lists(
        request_payload.get("best_for"),
        research_signal_list(research_signals, "bestForHints", limit=6),
        payload.get("bestFor"),
        fallback["bestFor"],
        limit=8,
    )
    not_best_for = merge_string_lists(
        request_payload.get("not_best_for"),
        research_signal_list(research_signals, "notBestForHints", limit=6),
        payload.get("notBestFor"),
        fallback["notBestFor"],
        limit=8,
    )
    routing_keywords = merge_string_lists(
        research_signal_list(research_signals, "routingKeywordHints", limit=6),
        research_signal_list(research_signals, "signatureBeliefs", limit=6),
        research_signal_list(research_signals, "decisionPatterns", limit=5),
        research_signal_list(research_signals, "notableCases", limit=4),
        request_payload.get("categories"),
        request_payload.get("best_for"),
        [
            request_payload.get("name"),
            request_payload.get("focus"),
            request_payload.get("use_case"),
        ],
        payload.get("routingKeywords"),
        fallback["routingKeywords"],
        limit=12,
    )
    conversation_starters = merge_string_lists(
        research_signal_list(
            research_signals,
            "conversationStarterHints",
            limit=2,
            item_limit=160,
        ),
        [
            f"如果按{belief}来判断，这件事我该怎么推进？"
            for belief in research_signal_list(research_signals, "signatureBeliefs", limit=2)
        ],
        payload.get("conversationStarters"),
        fallback["conversationStarters"],
        limit=4,
        item_limit=160,
    )

    profile: dict[str, object] = {
        "routerSummary": router_summary[:300] or fallback["routerSummary"],
        "expertise": expertise or fallback["expertise"],
        "exampleQuestions": questions or fallback["exampleQuestions"],
        "categories": categories or fallback["categories"],
        "bestFor": best_for or fallback["bestFor"],
        "notBestFor": not_best_for or fallback["notBestFor"],
        "routingKeywords": routing_keywords or fallback["routingKeywords"],
        "conversationStarters": conversation_starters or fallback["conversationStarters"],
        "qualityWarnings": [],
    }
    profile["qualityWarnings"] = build_quality_warnings(
        profile,
        request_payload,
        research_signals=research_signals,
        research_score=research_score,
    )
    return profile


def build_quality_warnings(
    profile: dict[str, object],
    request_payload: dict[str, object],
    *,
    research_signals: dict[str, object] | None = None,
    research_score: dict[str, object] | None = None,
) -> list[str]:
    warnings: list[str] = []
    if (
        not clean_string_list(request_payload.get("reference_urls"), limit=5, item_limit=500)
        and not _has_effective_research_evidence(research_signals, research_score)
    ):
        warnings.append("未提供参考链接，顾问画像主要基于用户输入和通用知识生成。")
    if len(clean_string_list(profile.get("bestFor"), limit=8)) < 2:
        warnings.append("bestFor 少于 2 项，建议补充更清晰的适用场景。")
    if len(clean_string_list(profile.get("notBestFor"), limit=8)) < 2:
        warnings.append("notBestFor 少于 2 项，建议补充不适用边界。")
    if len(clean_string_list(profile.get("routingKeywords"), limit=12)) < 4:
        warnings.append("routingKeywords 少于 4 项，可能影响语义路由命中。")
    if len(clean_string_list(profile.get("conversationStarters"), limit=4)) < 2:
        warnings.append("conversationStarters 少于 2 项，建议补充开场问题。")
    for warning in research_warning_list(research_score, limit=6):
        if warning not in warnings:
            warnings.append(warning)
    overall_tier = str((research_score or {}).get("overallTier") or "").strip()
    if overall_tier == "weak":
        tier_warning = "当前研究质量较弱，发布前建议人工补充资料并复核。"
        if tier_warning not in warnings:
            warnings.append(tier_warning)
    hallucination_risk = research_score.get("hallucinationRisk") if isinstance(research_score, dict) else None
    try:
        hallucination_risk_value = float(hallucination_risk)
    except (TypeError, ValueError):
        hallucination_risk_value = None
    if hallucination_risk_value is not None and hallucination_risk_value >= 0.65:
        risk_warning = "当前研究幻觉风险偏高，严肃场景请先核对关键事实。"
        if risk_warning not in warnings:
            warnings.append(risk_warning)
    return warnings


def _has_effective_research_evidence(
    research_signals: dict[str, object] | None,
    research_score: dict[str, object] | None,
) -> bool:
    if isinstance(research_signals, dict):
        try:
            if int(research_signals.get("sourceCount") or 0) > 0:
                return True
        except (TypeError, ValueError):
            pass
    if isinstance(research_score, dict):
        overall_tier = str(research_score.get("overallTier") or "").strip().lower()
        if overall_tier in {"medium", "strong"}:
            return True
        try:
            if float(research_score.get("sourceQualityScore") or 0) >= 0.5:
                return True
        except (TypeError, ValueError):
            pass
    return False
