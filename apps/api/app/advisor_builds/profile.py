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


def fallback_profile(request_payload: dict[str, object]) -> dict[str, object]:
    name = str(request_payload.get("name") or "自建顾问")
    focus = str(request_payload.get("focus") or "问题分析、决策建议和行动拆解")
    use_case = str(request_payload.get("use_case") or "帮助用户把问题想清楚并形成下一步行动")
    categories = clean_string_list(request_payload.get("categories"), limit=5)
    if not categories:
        categories = ["更多视角"]
    best_for = clean_string_list(request_payload.get("best_for"), limit=8)
    if not best_for:
        best_for = clean_string_list(
            [focus, use_case, f"{name}相关问题分析"],
            limit=8,
        )
    not_best_for = clean_string_list(request_payload.get("not_best_for"), limit=8)
    if not not_best_for:
        not_best_for = DEFAULT_NOT_BEST_FOR.copy()

    routing_keywords = clean_string_list(
        [name, focus, use_case, *categories, *best_for],
        limit=12,
    )
    conversation_starters = [
        f"请用{name}的视角帮我分析这个问题。",
        f"如果从{focus}出发，我下一步该怎么做？",
    ]
    profile: dict[str, object] = {
        "routerSummary": f"适合围绕{name}相关主题，提供{focus}方面的建议。",
        "expertise": [item for item in [focus, use_case, "思维顾问"] if item][:4],
        "exampleQuestions": conversation_starters.copy(),
        "categories": categories,
        "bestFor": best_for,
        "notBestFor": not_best_for,
        "routingKeywords": routing_keywords,
        "conversationStarters": conversation_starters,
        "qualityWarnings": [],
    }
    profile["qualityWarnings"] = build_quality_warnings(profile, request_payload)
    return profile


def normalize_profile(
    payload: object,
    request_payload: dict[str, object],
) -> dict[str, object]:
    fallback = fallback_profile(request_payload)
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
        payload.get("bestFor"),
        fallback["bestFor"],
        limit=8,
    )
    not_best_for = merge_string_lists(
        request_payload.get("not_best_for"),
        payload.get("notBestFor"),
        fallback["notBestFor"],
        limit=8,
    )
    routing_keywords = merge_string_lists(
        request_payload.get("categories"),
        request_payload.get("best_for"),
        request_payload.get("not_best_for"),
        [
            request_payload.get("name"),
            request_payload.get("focus"),
            request_payload.get("use_case"),
        ],
        payload.get("routingKeywords"),
        fallback["routingKeywords"],
        limit=12,
    )
    conversation_starters = clean_string_list(
        payload.get("conversationStarters"),
        limit=4,
    )

    profile: dict[str, object] = {
        "routerSummary": router_summary[:300] or fallback["routerSummary"],
        "expertise": expertise or fallback["expertise"],
        "exampleQuestions": questions or fallback["exampleQuestions"],
        "categories": categories or fallback["categories"],
        "bestFor": best_for or fallback["bestFor"],
        "notBestFor": not_best_for or fallback["notBestFor"],
        "routingKeywords": routing_keywords or fallback["routingKeywords"],
        "conversationStarters": conversation_starters
        or fallback["conversationStarters"],
        "qualityWarnings": [],
    }
    profile["qualityWarnings"] = build_quality_warnings(profile, request_payload)
    return profile


def build_quality_warnings(
    profile: dict[str, object],
    request_payload: dict[str, object],
) -> list[str]:
    warnings: list[str] = []
    if not clean_string_list(request_payload.get("reference_urls"), limit=5, item_limit=500):
        warnings.append("未提供参考链接，顾问画像主要基于用户输入和通用知识生成。")
    if len(clean_string_list(profile.get("bestFor"), limit=8)) < 2:
        warnings.append("bestFor 少于 2 项，建议补充更清晰的适用场景。")
    if len(clean_string_list(profile.get("notBestFor"), limit=8)) < 2:
        warnings.append("notBestFor 少于 2 项，建议补充不适用边界。")
    if len(clean_string_list(profile.get("routingKeywords"), limit=12)) < 4:
        warnings.append("routingKeywords 少于 4 项，可能影响语义路由命中。")
    if len(clean_string_list(profile.get("conversationStarters"), limit=4)) < 2:
        warnings.append("conversationStarters 少于 2 项，建议补充开场问题。")
    return warnings
