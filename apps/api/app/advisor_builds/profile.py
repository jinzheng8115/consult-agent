from __future__ import annotations

import re
import unicodedata


DEFAULT_NOT_BEST_FOR = ["法律意见", "医疗诊断", "实时政策查询"]
_PROFILE_LIST_PREFIX_RE = re.compile(r"^\s*(?:[-*]|\d+[.)、])\s*")
_PROFILE_TIMECODE_RE = re.compile(r"\b\d{1,2}:\d{2}(?::\d{2})?\b")
_PROFILE_MULTI_SPACE_RE = re.compile(r"\s+")
_PROFILE_NOISY_FRAGMENTS = (
    "关键词：",
    "关键词:",
    "processon",
    "年度总结模板",
    "podcast episode list",
    "rss",
    "加载中",
    "相关内容",
    "上一篇",
    "下一篇",
    "点击展开全文",
    "返回搜狐",
    "打开网易新闻",
    "app内阅读",
)
_PROFILE_TEMPLATE_HINTS = (
    "模板",
    "清单",
    "合集",
    "资料",
    "关键词",
    "processon",
    "rss",
    "podcast",
)
_PROFILE_EXCERPT_HINTS = (
    "提到",
    "强调",
    "总结",
    "指出",
    "写道",
    "说过",
    "访谈里",
    "播客里",
    "文章里",
    "课程里",
)
_PROFILE_NOT_FIT_SUGGESTION_MARKERS = (
    "建议",
    "请先",
    "先去",
    "优先",
    "最好",
    "避免",
    "保持",
    "改问",
)
_PROFILE_BEST_FOR_ACTION_MARKERS = (
    "怎么",
    "如何",
    "我该",
    "请用",
    "来判断",
    "来推进",
    "来拆解",
    "来分析",
)
_PROFILE_ALLOWED_STARTER_PREFIXES = (
    "我",
    "我们",
    "最近",
    "现在",
    "这次",
    "团队",
    "项目",
    "产品",
    "如果我",
    "能不能",
    "想请",
    "请帮我",
)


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


def sanitize_scene_list(
    value: object,
    *,
    limit: int,
    item_limit: int = 80,
    kind: str,
) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for raw in _iter_text_items(value):
        candidate = _normalize_profile_text(raw)
        if not candidate:
            continue
        if len(candidate) > item_limit:
            candidate = candidate[:item_limit].strip()
        candidate = _normalize_scene_item(candidate, kind=kind)
        if not candidate:
            continue
        signature = _scene_signature(candidate, kind=kind)
        if signature in seen:
            continue
        cleaned.append(candidate)
        seen.add(signature)
        if len(cleaned) >= limit:
            break
    return cleaned


def _iter_text_items(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(item) for item in value]
    return []


def _normalize_profile_text(value: str) -> str:
    normalized = unicodedata.normalize("NFC", str(value))
    normalized = _PROFILE_LIST_PREFIX_RE.sub("", normalized).strip()
    normalized = normalized.strip("`'\"“”‘’ ")
    normalized = _PROFILE_MULTI_SPACE_RE.sub(" ", normalized)
    return normalized


def _normalize_scene_item(text: str, *, kind: str) -> str:
    candidate = text.strip()
    if not candidate or _is_noisy_profile_text(candidate):
        return ""

    if kind == "conversation":
        if _looks_like_templated_opener(candidate):
            return ""
        if not _looks_like_natural_starter(candidate):
            return ""
        return candidate[:64].strip()

    if kind == "best_for":
        if _looks_like_non_label_best_for(candidate):
            return ""
        return candidate[:36].strip()

    if kind == "not_best_for":
        if _looks_like_non_boundary_item(candidate):
            return ""
        return candidate[:32].strip()

    if kind == "routing":
        candidate = _strip_scene_prefix(candidate)
        if not candidate:
            return ""
        if _looks_like_non_keyword(candidate):
            return ""
        return candidate[:24].strip()

    return candidate


def _strip_scene_prefix(text: str) -> str:
    candidate = text.strip()
    for prefix in (
        "帮助用户",
        "帮助你",
        "帮助团队",
        "适合咨询",
        "适合处理",
        "用于",
        "围绕",
        "聚焦",
    ):
        if candidate.startswith(prefix):
            candidate = candidate[len(prefix) :].strip(" ：:，,")
            break
    return candidate


def _is_noisy_profile_text(text: str) -> bool:
    lowered = text.lower()
    if any(fragment in lowered for fragment in _PROFILE_NOISY_FRAGMENTS):
        return True
    if _PROFILE_TIMECODE_RE.search(text):
        return True
    if _looks_like_template_title(text):
        return True
    if _looks_like_long_excerpt(text):
        return True
    return False


def _looks_like_template_title(text: str) -> bool:
    lowered = text.lower()
    has_separator = any(separator in text for separator in ("｜", "|", "/", "·", "•"))
    has_hint = any(hint in lowered for hint in _PROFILE_TEMPLATE_HINTS)
    looks_like_question = any(text.endswith(ending) for ending in ("？", "?", "吗", "么", "呢"))
    if has_separator and has_hint and not looks_like_question:
        return True
    if has_hint and not looks_like_question and len(text) <= 24:
        return True
    return False


def _looks_like_long_excerpt(text: str) -> bool:
    if len(text) <= 42:
        return False
    if any(text.endswith(ending) for ending in ("？", "?", "吗", "么", "呢")):
        return False
    return any(hint in text for hint in _PROFILE_EXCERPT_HINTS)


def _looks_like_templated_opener(text: str) -> bool:
    if any(quote in text for quote in ("「", "」", "“", "”")):
        return True
    if re.search(r"如果按.+(?:提到|强调|总结|指出|说过).+(?:来判断|来推进|来拆解)", text):
        return True
    if re.search(r"请用.+方式.+按.+帮我", text):
        return True
    return False


def _looks_like_natural_starter(text: str) -> bool:
    if len(text) > 64:
        return False
    if any(text.endswith(ending) for ending in ("？", "?", "吗", "么", "呢")):
        return True
    return text.startswith(_PROFILE_ALLOWED_STARTER_PREFIXES) and len(text) <= 40


def _looks_like_non_label_best_for(text: str) -> bool:
    if not text or any(mark in text for mark in ("？", "?", "。", "；", ";")):
        return True
    if any(marker in text for marker in _PROFILE_BEST_FOR_ACTION_MARKERS):
        return True
    if "，" in text or "," in text or "：" in text or ":" in text:
        return True
    return False


def _looks_like_non_boundary_item(text: str) -> bool:
    if not text or any(mark in text for mark in ("？", "?", "。", "；", ";")):
        return True
    if any(marker in text for marker in _PROFILE_NOT_FIT_SUGGESTION_MARKERS) and len(text) > 8:
        return True
    if "，" in text or "," in text or "：" in text or ":" in text:
        return True
    return False


def _looks_like_non_keyword(text: str) -> bool:
    if not text or any(mark in text for mark in ("？", "?", "。", "；", ";")):
        return True
    if "，" in text or "," in text or "：" in text or ":" in text:
        return True
    if len(text) > 24:
        return True
    return False


def _scene_signature(text: str, *, kind: str) -> str:
    normalized = text.strip().lower()
    if kind == "conversation":
        for prefix in ("如果", "请用", "请从", "请", "按"):
            if normalized.startswith(prefix):
                normalized = normalized[len(prefix) :]
                break
        normalized = normalized.replace("这个顾问的", "")
        normalized = normalized.replace("视角", "")
        normalized = normalized.replace("出发", "")
        normalized = normalized.replace("帮我", "")
        normalized = normalized.replace("告诉我", "")
    return re.sub(r"[^\w\u4e00-\u9fff]", "", normalized)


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


def distillation_signal_list(
    distillation_summary: dict[str, object] | None,
    key: str,
    *,
    limit: int,
    item_limit: int = 80,
) -> list[str]:
    if not isinstance(distillation_summary, dict):
        return []
    return clean_string_list(
        distillation_summary.get(key),
        limit=limit,
        item_limit=item_limit,
    )


def fallback_profile(
    request_payload: dict[str, object],
    research_signals: dict[str, object] | None = None,
    research_score: dict[str, object] | None = None,
    distillation_summary: dict[str, object] | None = None,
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
    best_for = sanitize_scene_list(
        merge_string_lists(
            request_payload.get("best_for"),
            research_signal_list(research_signals, "bestForHints", limit=6, item_limit=160),
            limit=12,
            item_limit=160,
        ),
        kind="best_for",
        limit=8,
        item_limit=36,
    )
    if not best_for:
        best_for = sanitize_scene_list(
            [focus, use_case, f"{name}相关问题分析"],
            kind="best_for",
            limit=8,
            item_limit=36,
        )
    not_best_for = sanitize_scene_list(
        merge_string_lists(
            request_payload.get("not_best_for"),
            research_signal_list(research_signals, "notBestForHints", limit=6, item_limit=160),
            limit=12,
            item_limit=160,
        ),
        kind="not_best_for",
        limit=8,
        item_limit=32,
    )
    if not not_best_for:
        not_best_for = DEFAULT_NOT_BEST_FOR.copy()

    signal_keywords = sanitize_scene_list(
        merge_string_lists(
            research_signal_list(research_signals, "routingKeywordHints", limit=6, item_limit=160),
            research_signal_list(research_signals, "signatureBeliefs", limit=6, item_limit=160),
            research_signal_list(research_signals, "decisionPatterns", limit=5, item_limit=160),
            research_signal_list(research_signals, "notableCases", limit=4, item_limit=160),
            distillation_signal_list(distillation_summary, "coreMentalModels", limit=6, item_limit=160),
            distillation_signal_list(distillation_summary, "decisionHeuristics", limit=6, item_limit=160),
            limit=20,
            item_limit=160,
        ),
        kind="routing",
        limit=10,
        item_limit=24,
    )
    routing_keywords = sanitize_scene_list(
        [name, focus, use_case, *signal_keywords, *categories, *best_for],
        kind="routing",
        limit=12,
        item_limit=24,
    )
    conversation_starters = sanitize_scene_list(
        merge_string_lists(
            research_signal_list(
                research_signals,
                "conversationStarterHints",
                limit=4,
                item_limit=160,
            ),
            [
                f"站在{name}的视角，这件事最该先判断什么？",
                f"如果只能先做一步，我现在最该推进什么？",
                f"围绕{focus}来看，我下一步最该怎么做？",
                "这件事里最容易被我忽略的风险是什么？",
            ],
            limit=8,
            item_limit=160,
        ),
        kind="conversation",
        limit=4,
        item_limit=64,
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
    distillation_summary: dict[str, object] | None = None,
) -> dict[str, object]:
    fallback = fallback_profile(
        request_payload,
        research_signals,
        research_score,
        distillation_summary,
    )
    if not isinstance(payload, dict):
        return fallback

    router_summary = str(payload.get("routerSummary") or fallback["routerSummary"]).strip()
    expertise = clean_string_list(payload.get("expertise"), limit=6)
    questions = sanitize_scene_list(
        payload.get("exampleQuestions"),
        kind="conversation",
        limit=4,
        item_limit=64,
    )
    categories = merge_string_lists(
        request_payload.get("categories"),
        payload.get("categories"),
        fallback["categories"],
        limit=5,
    )
    best_for = sanitize_scene_list(
        merge_string_lists(
            request_payload.get("best_for"),
            research_signal_list(research_signals, "bestForHints", limit=6, item_limit=160),
            payload.get("bestFor"),
            fallback["bestFor"],
            limit=16,
            item_limit=160,
        ),
        kind="best_for",
        limit=8,
        item_limit=36,
    )
    not_best_for = sanitize_scene_list(
        merge_string_lists(
            request_payload.get("not_best_for"),
            research_signal_list(research_signals, "notBestForHints", limit=6, item_limit=160),
            payload.get("notBestFor"),
            fallback["notBestFor"],
            limit=16,
            item_limit=160,
        ),
        kind="not_best_for",
        limit=8,
        item_limit=32,
    )
    routing_keywords = sanitize_scene_list(
        merge_string_lists(
            research_signal_list(research_signals, "routingKeywordHints", limit=6, item_limit=160),
            research_signal_list(research_signals, "signatureBeliefs", limit=6, item_limit=160),
            research_signal_list(research_signals, "decisionPatterns", limit=5, item_limit=160),
            research_signal_list(research_signals, "notableCases", limit=4, item_limit=160),
            distillation_signal_list(distillation_summary, "coreMentalModels", limit=6, item_limit=160),
            distillation_signal_list(distillation_summary, "decisionHeuristics", limit=6, item_limit=160),
            request_payload.get("categories"),
            request_payload.get("best_for"),
            [
                request_payload.get("name"),
                request_payload.get("focus"),
                request_payload.get("use_case"),
            ],
            payload.get("routingKeywords"),
            fallback["routingKeywords"],
            limit=24,
            item_limit=160,
        ),
        kind="routing",
        limit=12,
        item_limit=24,
    )
    conversation_starters = sanitize_scene_list(
        merge_string_lists(
            research_signal_list(
                research_signals,
                "conversationStarterHints",
                limit=4,
                item_limit=160,
            ),
            payload.get("conversationStarters"),
            fallback["conversationStarters"],
            limit=12,
            item_limit=160,
        ),
        kind="conversation",
        limit=4,
        item_limit=64,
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
