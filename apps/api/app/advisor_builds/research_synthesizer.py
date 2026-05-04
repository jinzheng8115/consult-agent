from __future__ import annotations

from collections import defaultdict
import re

from .research import (
    ResearchMode,
    build_research_mode_note,
    classify_advisor_request,
    lookup_persona_signals,
    normalize_research_mode,
)

_CREDIBILITY_SCORES = {
    "high": 0.95,
    "medium": 0.72,
    "low": 0.45,
}
_GENERIC_SIGNAL_TOKENS = (
    "用户输入",
    "顾问定位",
    "问题分析",
    "行动建议",
    "综合抽象",
)
_NOISE_SIGNAL_TOKENS = (
    "apple podcasts",
    "podcast episode list",
    "episodes",
    "rss feed",
    "相关内容",
    "图表来源",
    "听播客",
    "已订阅",
    "privacy:",
    "loading",
    "问卷链接",
)


def synthesize_research_assets(
    *,
    plan: dict[str, object],
    sources: list[dict[str, object]],
    extractions: list[dict[str, object]],
    request_payload: dict[str, object],
) -> dict[str, object]:
    advisor_type = str(plan.get("advisorType") or "").strip()
    mode = normalize_research_mode(advisor_type or classify_advisor_request(request_payload))
    persona_signals = lookup_persona_signals(request_payload, mode=mode)
    evidence_sources = _collect_evidence_sources(sources)
    extraction_index = _index_extractions(extractions)

    weighted_beliefs = _collect_weighted_strings(
        evidence_sources,
        extraction_index,
        key="beliefs",
        fallback=persona_signals.get("signatureBeliefs"),
    )
    weighted_patterns = _collect_weighted_strings(
        evidence_sources,
        extraction_index,
        key="patterns",
    )
    weighted_tone = _collect_weighted_strings(
        evidence_sources,
        extraction_index,
        key="tone",
        fallback=persona_signals.get("toneDescriptors"),
    )
    weighted_cases = _collect_weighted_strings(
        evidence_sources,
        extraction_index,
        key="cases",
        fallback=persona_signals.get("notableCases"),
    )
    weighted_limits = _collect_weighted_strings(
        evidence_sources,
        extraction_index,
        key="limits",
    )
    supporting_snippets = _collect_weighted_strings(
        evidence_sources,
        extraction_index,
        key="supportingSnippets",
        limit=6,
        item_limit=200,
    )
    weighted_source_quality_notes = _collect_weighted_strings(
        evidence_sources,
        extraction_index,
        key="sourceQualityNotes",
        limit=8,
        item_limit=140,
    )

    signature_beliefs = _finalize_weighted_strings(weighted_beliefs, limit=6)
    decision_patterns = _finalize_weighted_strings(weighted_patterns, limit=5)
    tone_descriptors = _finalize_weighted_strings(weighted_tone, limit=5)
    notable_cases = _finalize_weighted_strings(weighted_cases, limit=4)
    limitations = _finalize_weighted_strings(weighted_limits, limit=5)
    supporting_evidence = _finalize_weighted_strings(
        supporting_snippets,
        limit=6,
        min_score=0.0,
    )
    source_quality_notes = _finalize_weighted_strings(
        weighted_source_quality_notes,
        limit=8,
        min_score=0.0,
    )

    best_for_hints = _dedupe_string_list(
        [
            *_clean_string_list(request_payload.get("best_for"), limit=6),
            str(request_payload.get("focus") or "").strip(),
            str(request_payload.get("use_case") or "").strip(),
        ],
        limit=6,
    )
    not_best_for_hints = _dedupe_string_list(
        [
            *_clean_string_list(request_payload.get("not_best_for"), limit=6),
            *limitations,
        ],
        limit=6,
    )

    source_quality_score = _compute_source_quality_score(evidence_sources)
    coverage_score = _compute_coverage_score(
        plan=plan,
        request_payload=request_payload,
        signature_beliefs=signature_beliefs,
        decision_patterns=decision_patterns,
        tone_descriptors=tone_descriptors,
        notable_cases=notable_cases,
        limitations=limitations,
        best_for_hints=best_for_hints,
        not_best_for_hints=not_best_for_hints,
    )
    consistency_score, conflicts = _compute_consistency_score(
        signature_beliefs=signature_beliefs,
        decision_patterns=decision_patterns,
        limitations=limitations,
    )
    specificity_score = _compute_specificity_score(
        request_payload=request_payload,
        signature_beliefs=signature_beliefs,
        decision_patterns=decision_patterns,
        notable_cases=notable_cases,
        supporting_evidence=supporting_evidence,
    )
    warnings = _build_score_warnings(
        mode=mode,
        evidence_sources=evidence_sources,
        source_quality_notes=source_quality_notes,
        signature_beliefs=signature_beliefs,
        decision_patterns=decision_patterns,
        limitations=limitations,
        not_best_for_hints=not_best_for_hints,
    )
    hallucination_risk = _compute_hallucination_risk(
        source_quality_score=source_quality_score,
        coverage_score=coverage_score,
        consistency_score=consistency_score,
        specificity_score=specificity_score,
        warning_count=len(warnings),
    )
    overall_tier = _determine_score_tier(
        source_quality_score=source_quality_score,
        coverage_score=coverage_score,
        consistency_score=consistency_score,
        specificity_score=specificity_score,
        hallucination_risk=hallucination_risk,
        evidence_count=len(evidence_sources),
    )
    preview_tier = overall_tier

    persona_summary = _build_persona_summary(
        request_payload=request_payload,
        beliefs=signature_beliefs,
        patterns=decision_patterns,
        tones=tone_descriptors,
        cases=notable_cases,
        overall_tier=overall_tier,
    )
    routing_keyword_hints = _dedupe_string_list(
        [
            *_clean_string_list(persona_signals.get("routingKeywordHints"), limit=6),
            *signature_beliefs,
            *decision_patterns,
            *notable_cases,
            *best_for_hints,
        ],
        limit=12,
    )
    conversation_starter_hints = _build_conversation_starters(
        request_payload=request_payload,
        persona_signals=persona_signals,
        signature_beliefs=signature_beliefs,
        decision_patterns=decision_patterns,
    )
    request_categories = _clean_string_list(request_payload.get("categories"), limit=5)
    domain_tags = (
        request_categories
        if request_categories
        else [_mode_domain_label(mode)]
    )

    signals = {
        "mode": mode,
        "advisorType": advisor_type or mode,
        "qualityTier": preview_tier,
        "sourceCount": len(evidence_sources),
        "enrichedSourceCount": len(sources),
        "focus": str(request_payload.get("focus") or "").strip(),
        "useCase": str(request_payload.get("use_case") or "").strip(),
        "bestForHints": best_for_hints,
        "notBestForHints": not_best_for_hints,
        "notesPresent": bool(str(request_payload.get("notes") or "").strip()),
        "personaSummary": persona_summary,
        "signatureBeliefs": signature_beliefs,
        "decisionPatterns": decision_patterns,
        "toneDescriptors": tone_descriptors,
        "notableCases": notable_cases,
        "limitations": limitations,
        "routingKeywordHints": routing_keyword_hints,
        "conversationStarterHints": conversation_starter_hints,
        "domainTags": domain_tags,
        "supportingEvidence": supporting_evidence,
        "sourceQualityNotes": source_quality_notes,
        "conflicts": conflicts,
        "modeNote": build_research_mode_note(mode),
    }

    score = {
        "overallTier": overall_tier,
        "coverageScore": coverage_score,
        "sourceQualityScore": source_quality_score,
        "consistencyScore": consistency_score,
        "specificityScore": specificity_score,
        "hallucinationRisk": hallucination_risk,
        "warnings": warnings,
    }
    return {"signals": signals, "score": score}


def _collect_evidence_sources(sources: list[dict[str, object]]) -> list[dict[str, object]]:
    return [
        source
        for source in sources
        if _is_evidence_source(source)
    ]


def _is_evidence_source(source: dict[str, object]) -> bool:
    if str(source.get("status") or "") != "ok":
        return False
    kind = str(source.get("kind") or "").strip()
    if kind == "user_reference":
        return True
    if str(source.get("sourceType") or "").strip() == "web":
        return bool(source.get("selected", True))
    return False


def _index_extractions(extractions: list[dict[str, object]]) -> dict[str, dict[str, object]]:
    indexed: dict[str, dict[str, object]] = {}
    fallback_count = 0
    for extraction in extractions:
        if not isinstance(extraction, dict):
            continue
        source_id = str(extraction.get("sourceId") or "").strip()
        if not source_id:
            fallback_count += 1
            source_id = f"extraction_{fallback_count}"
        indexed[source_id] = extraction
    return indexed


def _collect_weighted_strings(
    evidence_sources: list[dict[str, object]],
    extraction_index: dict[str, dict[str, object]],
    *,
    key: str,
    fallback: object = None,
    limit: int = 12,
    item_limit: int = 120,
) -> dict[str, float]:
    scores: dict[str, float] = defaultdict(float)
    for source in evidence_sources:
        source_id = str(source.get("id") or "").strip()
        extraction = extraction_index.get(source_id)
        if not isinstance(extraction, dict):
            continue
        weight = _source_weight(source)
        for item in _clean_string_list(
            extraction.get(key),
            limit=limit,
            item_limit=item_limit,
            sanitize_noise=True,
        ):
            scores[item] += weight
    if scores:
        return scores
    for item in _clean_string_list(
        fallback,
        limit=limit,
        item_limit=item_limit,
        sanitize_noise=True,
    ):
        scores[item] += 0.35
    return scores


def _finalize_weighted_strings(
    weighted_values: dict[str, float],
    *,
    limit: int,
    min_score: float = 0.25,
) -> list[str]:
    ranked = sorted(
        (
            (value, score)
            for value, score in weighted_values.items()
            if value and score >= min_score
        ),
        key=lambda item: (-item[1], item[0]),
    )
    return [value for value, _score in ranked[:limit]]


def _source_weight(source: dict[str, object]) -> float:
    kind = str(source.get("kind") or "").strip()
    if kind == "user_reference":
        return 0.78
    credibility = str(source.get("credibility") or "medium").strip().lower()
    return _CREDIBILITY_SCORES.get(credibility, 0.58)


def _compute_source_quality_score(evidence_sources: list[dict[str, object]]) -> float:
    if not evidence_sources:
        return 0.18
    average_weight = sum(_source_weight(source) for source in evidence_sources) / len(evidence_sources)
    count_bonus = min(0.18, 0.06 * max(len(evidence_sources) - 1, 0))
    return _clamp(average_weight + count_bonus)


def _compute_coverage_score(
    *,
    plan: dict[str, object],
    request_payload: dict[str, object],
    signature_beliefs: list[str],
    decision_patterns: list[str],
    tone_descriptors: list[str],
    notable_cases: list[str],
    limitations: list[str],
    best_for_hints: list[str],
    not_best_for_hints: list[str],
) -> float:
    slots = [
        str(item).strip()
        for item in plan.get("slots", [])
        if str(item).strip()
    ]
    if not slots:
        return 0.45

    filled = 0
    for slot in slots:
        if _slot_is_filled(
            slot=slot,
            request_payload=request_payload,
            signature_beliefs=signature_beliefs,
            decision_patterns=decision_patterns,
            tone_descriptors=tone_descriptors,
            notable_cases=notable_cases,
            limitations=limitations,
            best_for_hints=best_for_hints,
            not_best_for_hints=not_best_for_hints,
        ):
            filled += 1
    return _clamp(filled / len(slots))


def _slot_is_filled(
    *,
    slot: str,
    request_payload: dict[str, object],
    signature_beliefs: list[str],
    decision_patterns: list[str],
    tone_descriptors: list[str],
    notable_cases: list[str],
    limitations: list[str],
    best_for_hints: list[str],
    not_best_for_hints: list[str],
) -> bool:
    if slot == "identity":
        return bool(str(request_payload.get("name") or "").strip())
    if slot in {"signature_beliefs", "operating_principles", "frameworks"}:
        return bool(signature_beliefs or decision_patterns)
    if slot in {"decision_patterns", "methods", "problem_taxonomy"}:
        return bool(decision_patterns)
    if slot in {"expression_style", "tone"}:
        return bool(tone_descriptors)
    if slot in {"notable_cases", "examples"}:
        return bool(notable_cases)
    if slot == "boundaries":
        return bool(limitations or not_best_for_hints)
    if slot == "best_fit_questions":
        return bool(best_for_hints)
    if slot == "not_best_fit_questions":
        return bool(not_best_for_hints)
    return False


def _compute_consistency_score(
    *,
    signature_beliefs: list[str],
    decision_patterns: list[str],
    limitations: list[str],
) -> tuple[float, list[str]]:
    conflicts: list[str] = []
    values = [*signature_beliefs, *decision_patterns, *limitations]
    for index, value in enumerate(values):
        normalized = value.replace("不要", "").replace("不能", "").replace("不", "")
        if not normalized:
            continue
        for other in values[index + 1 :]:
            other_normalized = other.replace("不要", "").replace("不能", "").replace("不", "")
            if not other_normalized or normalized != other_normalized:
                continue
            if ("不" in value) != ("不" in other):
                conflicts.append(f"{value} / {other}")
    if conflicts:
        return 0.56, conflicts[:4]
    if signature_beliefs or decision_patterns:
        return 0.82, []
    return 0.68, []


def _compute_specificity_score(
    *,
    request_payload: dict[str, object],
    signature_beliefs: list[str],
    decision_patterns: list[str],
    notable_cases: list[str],
    supporting_evidence: list[str],
) -> float:
    specific_items = [
        item
        for item in [*signature_beliefs, *decision_patterns, *notable_cases, *supporting_evidence]
        if not any(token in item for token in _GENERIC_SIGNAL_TOKENS)
    ]
    request_bonus = 0.08 if str(request_payload.get("notes") or "").strip() else 0.0
    count_score = min(0.78, 0.16 * len(specific_items))
    return _clamp(0.18 + count_score + request_bonus)


def _build_score_warnings(
    *,
    mode: ResearchMode,
    evidence_sources: list[dict[str, object]],
    source_quality_notes: list[str],
    signature_beliefs: list[str],
    decision_patterns: list[str],
    limitations: list[str],
    not_best_for_hints: list[str],
) -> list[str]:
    warnings: list[str] = []
    has_evidence = bool(evidence_sources)
    if not evidence_sources:
        if mode == "custom_or_fictional":
            warnings.append("缺少可验证来源，本次生成主要依赖用户输入和顾问设定。")
        else:
            warnings.append("缺少可靠来源，仅能生成基础研究草稿。")
    elif len(evidence_sources) == 1:
        warnings.append("当前只有 1 个有效来源，交叉验证仍然偏弱。")

    if has_evidence and not signature_beliefs and not decision_patterns:
        warnings.append("未识别出稳定的信念或方法论信号，顾问画像会更偏通用。")
    if has_evidence and len(not_best_for_hints) < 2 and not limitations:
        warnings.append("边界信息不足，notBestFor 可能仍需人工补充。")

    for note in _filter_source_quality_notes_for_warning_display(
        source_quality_notes,
        has_evidence=has_evidence,
        evidence_count=len(evidence_sources),
        has_method_signals=bool(signature_beliefs or decision_patterns),
    )[:2]:
        if note not in warnings:
            warnings.append(note)
    return warnings


def _filter_source_quality_notes_for_warning_display(
    notes: list[str],
    *,
    has_evidence: bool,
    evidence_count: int,
    has_method_signals: bool,
) -> list[str]:
    filtered: list[str] = []
    for note in notes:
        normalized = str(note).strip()
        if not normalized:
            continue
        if normalized == "未识别出明显的信念或方法论表述。":
            if not has_evidence or has_method_signals:
                continue
            normalized = "公开来源里可直接抽取的方法论线索还不够稳定。"
        if normalized == "来源正文较短，抽取覆盖度有限。":
            if evidence_count <= 1:
                continue
            normalized = "部分来源篇幅较短，研究覆盖面仍可继续补强。"
        if normalized not in filtered:
            filtered.append(normalized)
    return filtered


def _compute_hallucination_risk(
    *,
    source_quality_score: float,
    coverage_score: float,
    consistency_score: float,
    specificity_score: float,
    warning_count: int,
) -> float:
    evidence_strength = (
        source_quality_score * 0.45
        + coverage_score * 0.2
        + consistency_score * 0.15
        + specificity_score * 0.2
    )
    penalty = min(0.22, warning_count * 0.04)
    return _clamp(1 - evidence_strength + penalty)


def _determine_score_tier(
    *,
    source_quality_score: float,
    coverage_score: float,
    consistency_score: float,
    specificity_score: float,
    hallucination_risk: float,
    evidence_count: int,
) -> str:
    if (
        evidence_count >= 2
        and source_quality_score >= 0.72
        and coverage_score >= 0.6
        and specificity_score >= 0.55
        and hallucination_risk <= 0.4
    ):
        return "strong"
    if (
        evidence_count >= 1
        and coverage_score >= 0.35
        and consistency_score >= 0.6
        and hallucination_risk <= 0.7
    ):
        return "medium"
    return "weak"
def _build_persona_summary(
    *,
    request_payload: dict[str, object],
    beliefs: list[str],
    patterns: list[str],
    tones: list[str],
    cases: list[str],
    overall_tier: str,
) -> str:
    focus = str(request_payload.get("focus") or "").strip()
    use_case = str(request_payload.get("use_case") or "").strip()
    segments = [beliefs[0] if beliefs else "", patterns[0] if patterns else "", tones[0] if tones else ""]
    signal_summary = "、".join(segment for segment in segments if segment)
    case_summary = f"，参考线索包括{cases[0][:60]}" if cases else ""
    base = signal_summary or focus or use_case or "用户定义的顾问任务"
    return f"当前研究{overall_tier}度为主，突出{base}{case_summary}。"


def _build_conversation_starters(
    *,
    request_payload: dict[str, object],
    persona_signals: dict[str, object],
    signature_beliefs: list[str],
    decision_patterns: list[str],
) -> list[str]:
    starters = _clean_string_list(
        persona_signals.get("conversationStarterHints"),
        limit=4,
        item_limit=160,
    )
    name = str(request_payload.get("name") or "这个顾问").strip()
    if signature_beliefs:
        starters.append(f"如果按「{signature_beliefs[0]}」来判断，这件事我下一步该怎么做？")
    if decision_patterns:
        starters.append(f"请用{name}的方式，按「{decision_patterns[0]}」帮我拆解当前问题。")
    focus = str(request_payload.get("focus") or "").strip()
    if focus:
        starters.append(f"围绕{focus}，现在最值得优先判断的是什么？")
    return _dedupe_string_list(starters, limit=4, item_limit=160)


def _mode_domain_label(mode: ResearchMode) -> str:
    if mode == "public_figure":
        return "公众人物顾问"
    if mode == "known_topic_or_brand":
        return "主题顾问"
    return "自定义顾问"


def _clean_string_list(
    value: object,
    *,
    limit: int,
    item_limit: int = 120,
    sanitize_noise: bool = False,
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
        candidate = str(item).strip()
        if sanitize_noise:
            candidate = _sanitize_signal_candidate(candidate)
        candidate = candidate[:item_limit]
        if not candidate or candidate in seen:
            continue
        cleaned.append(candidate)
        seen.add(candidate)
        if len(cleaned) >= limit:
            break
    return cleaned


def _sanitize_signal_candidate(value: str) -> str:
    normalized = " ".join(str(value or "").split()).strip(" ，,.;:[]()（）|/\\")
    if not normalized:
        return ""
    lowered = normalized.lower()
    if re.search(r"(?:^|[\s(])\d{1,2}:\d{2}(?::\d{2})?(?:[\s)|]|$)", normalized):
        return ""
    if any(token in lowered for token in _NOISE_SIGNAL_TOKENS):
        return ""
    if re.search(r"[🌀-🫿✀-➿☀-⛿]", normalized):
        return ""
    if normalized.count("...") >= 1 or "........................" in normalized:
        return ""
    digit_ratio = sum(char.isdigit() for char in normalized) / max(len(normalized), 1)
    if digit_ratio >= 0.2:
        return ""
    return normalized


def _dedupe_string_list(
    values: list[object],
    *,
    limit: int,
    item_limit: int = 120,
) -> list[str]:
    cleaned: list[str] = []
    seen: set[str] = set()
    for value in values:
        candidate = str(value).strip()[:item_limit]
        if not candidate or candidate in seen:
            continue
        cleaned.append(candidate)
        seen.add(candidate)
        if len(cleaned) >= limit:
            break
    return cleaned


def _clamp(value: float, minimum: float = 0.0, maximum: float = 1.0) -> float:
    return round(max(minimum, min(maximum, value)), 2)
