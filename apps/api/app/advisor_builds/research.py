from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Literal

from .schemas import AdvisorBuildSource


ResearchMode = Literal["public_figure", "known_topic_or_brand", "custom_or_fictional"]
ResearchQualityTier = Literal["strong", "medium", "weak"]

_CUSTOM_HINTS = (
    "内部",
    "我的",
    "自定义",
    "团队",
    "方法论",
    "虚构",
    "原创",
    "private",
    "internal",
    "custom",
)
_TOPIC_HINTS = (
    "advisor",
    "copilot",
    "framework",
    "method",
    "brand",
    "gpt",
    "ai",
)
_GENERIC_ADVISOR_NAME_TOKENS = (
    "投资",
    "复盘",
    "增长",
    "产品",
    "运营",
    "营销",
    "创业",
    "健身",
    "训练",
    "交易",
    "策略",
    "分析",
    "规划",
    "管理",
    "咨询",
    "理财",
    "品牌",
    "内容",
    "写作",
    "销售",
    "招聘",
    "面试",
    "学习",
    "教育",
)
_SUMMARY_NOISE_TOKENS = (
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
)

_PUBLIC_FIGURE_SIGNAL_PRESETS: dict[str, dict[str, object]] = {
    "段永平": {
        "personaSummary": "重视长期主义、能力圈和商业本质，强调不懂不做。",
        "signatureBeliefs": ["不懂不做", "长期主义", "做对的事，把事做对"],
        "notableCases": ["步步高经营实践", "对网易的长期投资", "围绕能力圈做判断"],
        "toneDescriptors": ["克制", "直接", "重视常识", "长期导向"],
        "routingKeywordHints": ["能力圈", "商业判断", "长期投资", "企业经营"],
        "conversationStarterHints": [
            "如果按不懂不做的原则，这件事我现在该不该下注？",
            "站在长期主义和能力圈的角度，我下一步该怎么判断？",
        ],
    }
}


@dataclass(slots=True)
class ResearchResult:
    mode: ResearchMode
    quality_tier: ResearchQualityTier
    sources: list[dict[str, str]]
    summary_markdown: str
    signals: dict[str, object]


@dataclass(slots=True)
class AdvisorSubject:
    raw_name: str
    canonical_name: str
    descriptors: list[str]


def normalize_research_mode(value: object) -> ResearchMode:
    normalized = str(value or "").strip()
    if normalized == "topic_advisor":
        return "known_topic_or_brand"
    if normalized in {"public_figure", "known_topic_or_brand", "custom_or_fictional"}:
        return normalized
    return "custom_or_fictional"


def classify_advisor_request(request_payload: dict[str, object]) -> ResearchMode:
    subject = extract_advisor_subject(request_payload.get("name"))
    custom_context = " ".join(
        str(request_payload.get(field) or "").strip()
        for field in ("focus", "use_case", "notes")
    ).lower()
    combined = " ".join(
        segment
        for segment in (
            subject.canonical_name,
            *subject.descriptors,
            str(request_payload.get("focus") or "").strip(),
            str(request_payload.get("use_case") or "").strip(),
            str(request_payload.get("notes") or "").strip(),
        )
        if segment
    ).lower()

    if any(token in custom_context for token in _CUSTOM_HINTS):
        return "custom_or_fictional"
    if _looks_like_topic_or_generic_advisor(subject, request_payload):
        return "known_topic_or_brand"
    if _looks_like_public_figure_name(subject.canonical_name):
        return "public_figure"
    if any(token in combined for token in _TOPIC_HINTS):
        return "known_topic_or_brand"
    if any(token in str(request_payload.get("name") or "").lower() for token in _CUSTOM_HINTS):
        return "custom_or_fictional"
    return "custom_or_fictional"


def extract_advisor_subject(name: object) -> AdvisorSubject:
    raw_name = str(name or "").strip()
    if not raw_name:
        return AdvisorSubject(raw_name="", canonical_name="", descriptors=[])

    descriptors: list[str] = []
    candidate = raw_name

    bracket_match = re.search(r"[（(](?P<desc>[^()（）]{1,80})[)）]\s*$", candidate)
    if bracket_match:
        descriptor = bracket_match.group("desc").strip()
        if descriptor:
            descriptors.append(descriptor)
        candidate = candidate[: bracket_match.start()].strip()

    separator_match = re.search(r"\s*[-|丨｜:：]\s*(?P<desc>[^-|丨｜:：]{1,80})$", candidate)
    if separator_match:
        descriptor = separator_match.group("desc").strip()
        if descriptor and descriptor not in descriptors:
            descriptors.append(descriptor)
        candidate = candidate[: separator_match.start()].strip()

    candidate = _strip_trailing_role_suffix(candidate).strip()
    canonical_name = candidate or raw_name
    return AdvisorSubject(
        raw_name=raw_name,
        canonical_name=canonical_name,
        descriptors=descriptors,
    )


def build_research_result(
    request_payload: dict[str, object],
    *,
    mode: ResearchMode,
    collected_sources: list[AdvisorBuildSource],
    plan: dict[str, object] | None = None,
    executor_sources: list[dict[str, object]] | None = None,
) -> ResearchResult:
    synthesized_sources = build_research_sources(
        request_payload,
        mode=mode,
        collected_sources=collected_sources,
        executor_sources=executor_sources or [],
    )
    evidence_count = _count_evidence_sources(synthesized_sources)
    quality_tier = determine_quality_tier(mode, evidence_count)
    persona_signals = lookup_persona_signals(request_payload, mode=mode)
    summary_markdown = _build_research_summary(
        request_payload,
        mode=mode,
        sources=synthesized_sources,
        research_signals={
            "sourceCount": evidence_count,
            "enrichedSourceCount": len(synthesized_sources),
            **persona_signals,
        },
        research_score={"overallTier": quality_tier, "warnings": []},
    )
    signals = {
        "mode": mode,
        "qualityTier": quality_tier,
        "sourceCount": evidence_count,
        "enrichedSourceCount": len(synthesized_sources),
        "focus": str(request_payload.get("focus") or "").strip(),
        "useCase": str(request_payload.get("use_case") or "").strip(),
        "bestForHints": [str(item).strip() for item in request_payload.get("best_for", [])],
        "notBestForHints": [
            str(item).strip() for item in request_payload.get("not_best_for", [])
        ],
        "notesPresent": bool(str(request_payload.get("notes") or "").strip()),
    }
    if isinstance(plan, dict):
        advisor_type = str(plan.get("advisorType") or "").strip()
        if advisor_type:
            signals["advisorType"] = advisor_type
    signals.update(persona_signals)
    return ResearchResult(
        mode=mode,
        quality_tier=quality_tier,
        sources=synthesized_sources,
        summary_markdown=summary_markdown,
        signals=signals,
    )


def lookup_persona_signals(
    request_payload: dict[str, object],
    *,
    mode: ResearchMode,
) -> dict[str, object]:
    if mode != "public_figure":
        return {}

    name = extract_advisor_subject(request_payload.get("name")).canonical_name
    preset = _PUBLIC_FIGURE_SIGNAL_PRESETS.get(name)
    if not preset:
        return {}

    return {
        key: value.copy() if isinstance(value, list) else value
        for key, value in preset.items()
    }


def determine_quality_tier(
    mode: ResearchMode,
    evidence_count: int,
) -> ResearchQualityTier:
    return _determine_quality_tier(mode, evidence_count)


def build_research_sources(
    request_payload: dict[str, object],
    *,
    mode: ResearchMode,
    collected_sources: list[AdvisorBuildSource],
    executor_sources: list[dict[str, object]],
) -> list[dict[str, object]]:
    return _build_research_sources(
        request_payload,
        mode=mode,
        collected_sources=collected_sources,
        executor_sources=executor_sources,
    )


def build_research_summary(
    request_payload: dict[str, object],
    *,
    mode: ResearchMode,
    sources: list[dict[str, object]],
    research_signals: dict[str, object] | None,
    research_score: dict[str, object] | None,
) -> str:
    return _build_research_summary(
        request_payload,
        mode=mode,
        sources=sources,
        research_signals=research_signals or {},
        research_score=research_score or {},
    )


def build_research_mode_note(mode: ResearchMode) -> str:
    return {
        "public_figure": "按公众人物候选处理，优先尝试公开网页检索，并保留启发式画像兜底。",
        "known_topic_or_brand": "按已知主题或品牌处理，优先尝试实时网页补充，并保留本地规则线索。",
        "custom_or_fictional": "按自定义或虚构顾问处理，默认跳过公共网页富集。",
    }[mode]


def _looks_like_public_figure_name(name: str) -> bool:
    normalized_name = extract_advisor_subject(name).canonical_name
    compact_name = normalized_name.replace(" ", "").strip()
    if not compact_name or len(compact_name) > 8:
        return _looks_like_latin_public_figure_name(normalized_name)
    if any(token in compact_name for token in ("顾问", "老师", "团队", "公司", "内部")):
        return False
    if any(token in compact_name for token in _GENERIC_ADVISOR_NAME_TOKENS):
        return False
    if len(compact_name) > 6:
        return False
    return all("\u4e00" <= char <= "\u9fff" for char in compact_name)


def _looks_like_latin_public_figure_name(name: str) -> bool:
    if not name:
        return False

    compact = re.sub(r"\s+", " ", name).strip()
    if any(token in compact.lower() for token in _TOPIC_HINTS):
        return False
    if any(token in compact for token in ("顾问", "老师", "团队", "公司", "内部")):
        return False

    parts = compact.split(" ")
    if len(parts) < 2 or len(parts) > 4:
        return False

    cleaned_parts: list[str] = []
    for part in parts:
        cleaned = re.sub(r"[^A-Za-z'.-]", "", part).strip(".-'")
        if len(cleaned) < 2:
            return False
        if not re.fullmatch(r"[A-Za-z][A-Za-z'.-]*", cleaned):
            return False
        cleaned_parts.append(cleaned)

    return len(cleaned_parts) >= 2


def _looks_like_topic_or_generic_advisor(
    subject: AdvisorSubject,
    request_payload: dict[str, object],
) -> bool:
    normalized_name = subject.canonical_name.replace(" ", "").strip().lower()
    if not normalized_name:
        return False

    combined = " ".join(
        segment
        for segment in (
            subject.canonical_name,
            *subject.descriptors,
            str(request_payload.get("focus") or "").strip(),
            str(request_payload.get("use_case") or "").strip(),
        )
        if segment
    ).lower()

    if any(token in normalized_name for token in _GENERIC_ADVISOR_NAME_TOKENS):
        return True
    if any(token in combined for token in _TOPIC_HINTS):
        return True
    if all("\u4e00" <= char <= "\u9fff" for char in normalized_name) and len(normalized_name) > 6:
        return True
    return False


def _strip_trailing_role_suffix(name: str) -> str:
    candidate = str(name or "").strip()
    if not candidate:
        return ""

    stripped = re.sub(
        r"(?:\s*(顾问|老师|博主|教练|导师|讲师|教授|创始人|投资人|创业者|up主|UP主|youtuber|youtube creator))+$",
        "",
        candidate,
        flags=re.I,
    ).strip()
    if stripped and stripped != candidate:
        return stripped
    return candidate


def _build_research_sources(
    request_payload: dict[str, object],
    *,
    mode: ResearchMode,
    collected_sources: list[AdvisorBuildSource],
    executor_sources: list[dict[str, object]],
) -> list[dict[str, object]]:
    sources: list[dict[str, object]] = []
    for source in collected_sources:
        _append_source_record(
            sources,
            {
                "kind": "user_reference",
                "title": source.title or source.url,
                "url": source.url,
                "summary": source.summary,
                "status": source.status,
            },
        )

    for source in executor_sources:
        if not isinstance(source, dict):
            continue
        _append_source_record(
            sources,
            {
                "kind": "web",
                "id": source.get("id"),
                "title": str(source.get("title") or source.get("url") or "").strip() or None,
                "url": str(source.get("url") or "").strip() or "local://web",
                "summary": str(source.get("summary") or "无摘要"),
                "status": str(source.get("status") or "ok"),
                "sourceType": str(source.get("sourceType") or "web"),
                "credibility": str(source.get("credibility") or "medium"),
                "selected": bool(source.get("selected", True)),
            },
        )
    name = str(request_payload.get("name") or "该顾问").strip()

    if mode == "public_figure":
        _append_source_record(
            sources,
            {
                "kind": "heuristic_profile",
                "title": f"{name} 公开画像草图",
                "url": "local://heuristic/public-profile",
                "summary": "基于顾问名称、用户输入和本地规则生成的离线人物画像占位，用于后续补充真实公开资料。",
                "status": "ok",
            },
        )
        _append_source_record(
            sources,
            {
                "kind": "heuristic_topics",
                "title": f"{name} 议题线索",
                "url": "local://heuristic/public-topics",
                "summary": "从用户提供的关注方向、使用场景和常见公开人物访谈主题中提炼候选研究线索。",
                "status": "ok",
            },
        )
    elif mode == "known_topic_or_brand":
        _append_source_record(
            sources,
            {
                "kind": "topic_outline",
                "title": f"{name} 主题线索",
                "url": "local://heuristic/topic-outline",
                "summary": "基于名称和需求描述生成的主题知识线索，暂未执行实时联网补充。",
                "status": "ok",
            },
        )

    return sources


def _append_source_record(
    sources: list[dict[str, object]],
    candidate: dict[str, object],
) -> None:
    url = str(candidate.get("url") or "").strip()
    if url:
        for index, existing in enumerate(sources):
            if str(existing.get("url") or "").strip() != url:
                continue
            sources[index] = _merge_source_records(existing, candidate)
            return
    sources.append(candidate)


def _merge_source_records(
    existing: dict[str, object],
    candidate: dict[str, object],
) -> dict[str, object]:
    existing_is_executor = _is_executor_source(existing)
    candidate_is_executor = _is_executor_source(candidate)
    existing_is_successful_user_reference = _is_successful_user_reference(existing)
    candidate_is_failed_executor = candidate_is_executor and _is_failed_source(candidate)

    # Compatibility rule: a user-supplied source that already resolved successfully
    # must not be downgraded by a later realtime fetch failure for the same URL.
    # We still graft executor identity fields onto the merged record so
    # source-to-extraction mapping remains stable when extractions exist.
    if existing_is_successful_user_reference and candidate_is_failed_executor:
        return {
            **existing,
            "id": candidate.get("id") or existing.get("id"),
            "sourceType": candidate.get("sourceType") or existing.get("sourceType") or "web",
            "credibility": candidate.get("credibility") or existing.get("credibility"),
            "selected": candidate.get("selected", existing.get("selected", True)),
        }

    if candidate_is_executor and not existing_is_executor:
        merged = {**existing, **candidate}
        if not merged.get("title"):
            merged["title"] = existing.get("title")
        if not merged.get("summary"):
            merged["summary"] = existing.get("summary")
        if not merged.get("status"):
            merged["status"] = existing.get("status")
        return merged

    merged = {**candidate, **existing} if existing_is_executor and not candidate_is_executor else {
        **existing,
        **candidate,
    }
    if existing_is_executor and not candidate_is_executor:
        if not merged.get("title"):
            merged["title"] = candidate.get("title")
        if not merged.get("summary"):
            merged["summary"] = candidate.get("summary")
        return merged
    return merged


def _is_executor_source(source: dict[str, object]) -> bool:
    return bool(source.get("id")) or str(source.get("sourceType") or "") == "web"


def _is_successful_user_reference(source: dict[str, object]) -> bool:
    return source.get("kind") == "user_reference" and str(source.get("status") or "") == "ok"


def _is_failed_source(source: dict[str, object]) -> bool:
    return str(source.get("status") or "") == "failed"


def _count_evidence_sources(sources: list[dict[str, object]]) -> int:
    return sum(
        1
        for source in sources
        if str(source.get("status") or "") == "ok"
        and (
            source.get("kind") == "user_reference"
            or (
                str(source.get("sourceType") or "") == "web"
                and bool(source.get("selected", True))
            )
        )
    )


def _determine_quality_tier(
    mode: ResearchMode,
    evidence_count: int,
) -> ResearchQualityTier:
    if mode == "public_figure":
        if evidence_count >= 2:
            return "strong"
        return "medium"
    if mode == "known_topic_or_brand":
        return "medium" if evidence_count >= 1 else "weak"
    return "weak"


def _build_research_summary(
    request_payload: dict[str, object],
    *,
    mode: ResearchMode,
    sources: list[dict[str, object]],
    research_signals: dict[str, object],
    research_score: dict[str, object],
) -> str:
    name = str(request_payload.get("name") or "自建顾问").strip()
    focus = str(request_payload.get("focus") or "由用户输入和顾问名称推断").strip()
    use_case = str(
        request_payload.get("use_case") or "作为可对话的思维顾问"
    ).strip()
    notes = str(request_payload.get("notes") or "无").strip()
    signal_source_count = int(research_signals.get("sourceCount") or 0)
    enriched_source_count = int(research_signals.get("enrichedSourceCount") or len(sources))
    overall_tier = str(
        research_score.get("overallTier")
        or research_signals.get("qualityTier")
        or determine_quality_tier(mode, signal_source_count)
    ).strip()
    warning_items = _clean_signal_list(research_score.get("warnings"))
    lines = [
        f"# {name} 顾问调研摘要",
        "",
        f"- 顾问分类：{mode}",
        f"- 质量等级：{overall_tier}",
        f"- 聚焦方向：{focus}",
        f"- 使用场景：{use_case}",
        f"- 补充说明：{notes}",
        f"- 研究说明：{build_research_mode_note(mode)}",
        "",
        "## 研究信号",
        f"- 已记录真实证据来源数：{signal_source_count}",
        f"- 已记录扩展来源数：{enriched_source_count}",
        f"- 用户提供参考链接数：{len(request_payload.get('reference_urls', []) or [])}",
        f"- 用户提供 bestFor 提示数：{len(request_payload.get('best_for', []) or [])}",
        f"- 用户提供 notBestFor 提示数：{len(request_payload.get('not_best_for', []) or [])}",
        "",
        "## 人物信号",
    ]
    signature_beliefs = _clean_signal_list(research_signals.get("signatureBeliefs"))
    decision_patterns = _clean_signal_list(research_signals.get("decisionPatterns"))
    notable_cases = _clean_signal_list(research_signals.get("notableCases"))
    tone_descriptors = _clean_signal_list(research_signals.get("toneDescriptors"))
    limitations = _clean_signal_list(research_signals.get("limitations"))
    if signature_beliefs or decision_patterns or notable_cases or tone_descriptors:
        if signature_beliefs:
            lines.append(f"- 标志性信念：{'、'.join(signature_beliefs)}")
        if decision_patterns:
            lines.append(f"- 判断模式：{'、'.join(decision_patterns)}")
        if notable_cases:
            lines.append(f"- 代表性案例：{'、'.join(notable_cases)}")
        if tone_descriptors:
            lines.append(f"- 表达风格：{'、'.join(tone_descriptors)}")
        if limitations:
            lines.append(f"- 边界与限制：{'、'.join(limitations)}")
    else:
        lines.append("- 当前没有识别到明确的人物化信号，主要依赖用户输入。")

    if warning_items:
        lines.extend(
            [
                "",
                "## 风险提醒",
                *[f"- {warning}" for warning in warning_items],
            ]
        )

    lines.extend(
        [
            "",
            "## 研究来源",
        ]
    )
    visible_sources = [
        source
        for source in sources
        if str(source.get("status") or "").strip() == "ok"
        and (
            source.get("kind") == "user_reference"
            or str(source.get("sourceType") or "").strip() != "web"
            or bool(source.get("selected", True))
        )
    ]
    if visible_sources:
        for source in visible_sources:
            title = source.get("title") or "未命名来源"
            url = source.get("url") or "local://heuristic"
            summary = _sanitize_summary_text(source.get("summary") or "无摘要")
            lines.append(f"- {title} ({url})：{summary}")
    else:
        lines.append("- 当前没有外部来源，后续可通过用户补充资料增强。")
    return "\n".join(lines)


def _clean_signal_list(value: object) -> list[str]:
    if isinstance(value, str):
        items = [value]
    elif isinstance(value, list):
        items = value
    else:
        return []
    return [str(item).strip() for item in items if str(item).strip()]


def _sanitize_summary_text(value: object) -> str:
    normalized = " ".join(str(value or "").split()).strip()
    if not normalized:
        return "无摘要"
    if re.search(r"(?:^|[\s(])\d{1,2}:\d{2}(?::\d{2})?(?:[\s)|]|$)", normalized):
        return "来源文本含较多目录或转录噪声，已省略正文摘要。"
    lowered = normalized.lower()
    if any(token in lowered for token in _SUMMARY_NOISE_TOKENS):
        return "来源文本更偏平台目录或导流信息，已仅保留来源标识。"
    return normalized[:240]
