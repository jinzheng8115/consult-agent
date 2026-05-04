from __future__ import annotations

import re

from app.advisor_create_intake.schemas import (
    AdvisorCreateCandidate,
    AdvisorCreateIntakeRequest,
    AdvisorCreateIntakeResponse,
    AdvisorCreatePrefill,
)
from app.advisor_create_intake.templates import CREATE_DIRECTION_TEMPLATES, CreateDirectionTemplate
from app.llm.service import generate_create_intake_candidates

_GENERIC_NEED_TERMS = (
    "投资",
    "判断",
    "风险",
    "评估",
    "内容",
    "增长",
    "顾问",
    "视角",
    "方向",
    "策略",
)

_INTAKE_INTENT_PREFIXES = (
    "我想",
    "想找",
    "想要",
    "帮我",
    "创建",
    "建立",
    "做一个",
)

_ADVISOR_DIRECTION_SUFFIXES = ("顾问",)
_DIRECTION_SCENE_SPLIT_RE = re.compile(r"\s*[-—–]+\s*", re.ASCII)
_PREFILL_TEXT_MAX_LENGTH = 240
_CRYPTO_TERMS = ("加密", "加密货币", "比特币", "btc", "eth", "以太坊", "币圈", "山寨", "代币")
_SHORT_TERM_TERMS = ("短线", "波段", "高频", "超短", "追涨", "杀跌", "做t", "做T", "频繁")
_RISK_CONTROL_TERMS = ("风险", "风控", "止损", "止盈", "回撤", "仓位", "杠杆", "纠偏")
_REVIEW_TERMS = ("复盘", "判断", "决策", "总结", "校准")


def _looks_like_name_fragment(value: str) -> bool:
    normalized = value.strip()
    if any(term in normalized for term in _GENERIC_NEED_TERMS):
        return False
    if any(prefix in normalized for prefix in _INTAKE_INTENT_PREFIXES):
        return False
    if re.fullmatch(r"[\u4e00-\u9fff·]{2,8}", normalized):
        return True
    if re.fullmatch(r"[A-Za-z][A-Za-z .'-]{1,30}", normalized):
        return True
    if re.fullmatch(r"[A-Z][a-z]+(?: [A-Z][a-z]+){1,3}", normalized):
        return True
    return False


def _parse_explicit_advisor_direction(query: str) -> tuple[str, str | None] | None:
    normalized = query.strip()
    if not normalized:
        return None
    if any(normalized.startswith(prefix) for prefix in _INTAKE_INTENT_PREFIXES):
        return None

    parts = _DIRECTION_SCENE_SPLIT_RE.split(normalized, maxsplit=1)
    direction_name = parts[0].strip()
    if not direction_name:
        return None
    if not any(direction_name.endswith(suffix) for suffix in _ADVISOR_DIRECTION_SUFFIXES):
        return None

    use_case = parts[1].strip() if len(parts) == 2 else None
    return direction_name, use_case or None


def _truncate_prefill_text(value: str | None) -> str | None:
    if value is None:
        return None
    truncated = value[:_PREFILL_TEXT_MAX_LENGTH].strip()
    return truncated or None


def _looks_like_named_target(query: str) -> bool:
    normalized = query.strip()
    lowered = normalized.lower()

    if not normalized:
        return False
    if _parse_explicit_advisor_direction(normalized) is not None:
        return True
    if "（" in normalized and "）" in normalized:
        prefix = normalized.split("（", 1)[0].strip()
        if _looks_like_name_fragment(prefix):
            return True
    if "(" in normalized and ")" in normalized and re.search(r"[A-Za-z]", normalized):
        prefix = normalized.split("(", 1)[0].strip()
        if _looks_like_name_fragment(prefix):
            return True
    if any(term in normalized for term in _GENERIC_NEED_TERMS):
        return False
    if any(prefix in normalized for prefix in _INTAKE_INTENT_PREFIXES):
        return False
    if _looks_like_name_fragment(normalized):
        return True
    if lowered.startswith("the "):
        return False
    return False


def _build_direct_prefill(
    query: str,
    use_case: str | None,
    notes: str | None,
) -> AdvisorCreatePrefill:
    direction = _parse_explicit_advisor_direction(query)
    if direction is not None:
        direction_name, direction_use_case = direction
        return AdvisorCreatePrefill(
            name=direction_name,
            useCase=use_case or _truncate_prefill_text(direction_use_case),
            notes=notes,
        )

    normalized_name = query.split("（", 1)[0].split("(", 1)[0].strip()
    return AdvisorCreatePrefill(
        name=normalized_name or query,
        useCase=use_case,
        notes=notes,
    )


def _candidate_from_template(
    query: str,
    template: CreateDirectionTemplate,
    display_name: str | None = None,
    rank: str = "alternative",
) -> AdvisorCreateCandidate:
    candidate_name = display_name or template.name
    return AdvisorCreateCandidate(
        key=template.key,
        name=candidate_name,
        candidateType=template.candidateType,
        candidateRank=rank,
        generationSource="template_fallback",
        coreLens=template.coreLens,
        whyFit=f"你的需求“{query}”更接近“{candidate_name}”这类处理框架。",
        limitations="这是待创建方向，不等于现成专家本人背书。",
        prefill=AdvisorCreatePrefill(
            name=candidate_name,
            focus=template.focus,
            useCase=template.useCase,
            categories=template.categories,
            bestFor=template.bestFor,
            notBestFor=template.notBestFor,
            notes=template.notes,
        ),
    )


def _normalize_llm_candidates(
    candidates: list[AdvisorCreateCandidate],
) -> list[AdvisorCreateCandidate]:
    return [
        candidate.model_copy(
            update={
                "candidateRank": "primary" if index == 0 else "alternative",
                "generationSource": "llm",
            }
        )
        for index, candidate in enumerate(candidates)
    ]


def _contains_any(text: str, terms: tuple[str, ...]) -> bool:
    lowered = text.lower()
    return any(term.lower() in lowered for term in terms)


def _query_domain_label(query: str) -> str:
    if _contains_any(query, _CRYPTO_TERMS):
        return "加密资产"
    if _contains_any(query, _SHORT_TERM_TERMS):
        return "短线交易"
    return "投资"


def _build_fallback_candidate_name(
    query: str,
    template: CreateDirectionTemplate,
    used_names: set[str],
) -> str:
    domain_label = _query_domain_label(query)
    query_has_crypto = _contains_any(query, _CRYPTO_TERMS)
    query_has_short_term = _contains_any(query, _SHORT_TERM_TERMS)
    query_has_risk = _contains_any(query, _RISK_CONTROL_TERMS)
    query_has_review = _contains_any(query, _REVIEW_TERMS)

    candidates_by_template = {
        "trading-discipline": [
            "追涨杀跌风险控制顾问" if "追涨" in query or "杀跌" in query else None,
            "短线交易纪律复盘顾问" if query_has_short_term or query_has_review else None,
            f"{domain_label}交易纪律顾问",
        ],
        "crypto-positioning": [
            "加密资产仓位判断顾问" if query_has_crypto else None,
            "加密资产节奏控制顾问" if query_has_crypto and query_has_risk else None,
            f"{domain_label}仓位判断顾问",
        ],
        "momentum-risk-control": [
            f"{domain_label}风险控制顾问" if query_has_risk else None,
            "趋势交易风控顾问" if query_has_short_term else None,
            f"{domain_label}回撤控制顾问",
        ],
        "investment-decision": [
            f"{domain_label}决策复盘顾问" if query_has_review or query_has_short_term else None,
            f"{domain_label}判断校准顾问",
            template.name,
        ],
        "anti-fragile-risk": [
            f"{domain_label}风险暴露判断顾问" if query_has_risk or query_has_crypto else None,
            "反脆弱风险判断顾问",
        ],
        "content-growth-chinese": [
            "中文内容增长顾问",
        ],
    }

    for candidate_name in candidates_by_template.get(template.key, []):
        normalized_name = (candidate_name or "").strip()
        if normalized_name and normalized_name not in used_names:
            return normalized_name
    fallback_name = template.name
    if fallback_name in used_names:
        return f"{domain_label}{fallback_name}"
    return fallback_name


def _select_template_candidates(query: str) -> list[AdvisorCreateCandidate]:
    scored: list[tuple[int, CreateDirectionTemplate]] = []
    lowered = query.lower()
    for template in CREATE_DIRECTION_TEMPLATES:
        score = sum(1 for signal in template.fitSignals if signal.lower() in lowered)
        if score > 0:
            scored.append((score, template))
    scored.sort(key=lambda item: (-item[0], item[1].key))
    selected = [template for _, template in scored[:3]]
    if len(selected) < 3:
        selected_keys = {template.key for template in selected}
        for template in CREATE_DIRECTION_TEMPLATES:
            if template.key in selected_keys:
                continue
            selected.append(template)
            selected_keys.add(template.key)
            if len(selected) == 3:
                break

    used_names: set[str] = set()
    candidates: list[AdvisorCreateCandidate] = []
    for index, template in enumerate(selected):
        display_name = _build_fallback_candidate_name(query, template, used_names)
        used_names.add(display_name)
        candidates.append(
            _candidate_from_template(
                query,
                template,
                display_name=display_name,
                rank="primary" if index == 0 else "alternative",
            )
        )
    return candidates


def create_intake(payload: dict[str, object]) -> AdvisorCreateIntakeResponse:
    request = AdvisorCreateIntakeRequest.model_validate(payload)
    query = request.query
    if request.creationType == "persona":
        return AdvisorCreateIntakeResponse(
            mode="direct_build",
            normalizedQuery=query,
            prefill=_build_direct_prefill(query, request.useCase, request.notes),
        )

    llm_payload = generate_create_intake_candidates(
        query=query,
        use_case=request.useCase,
        notes=request.notes,
        template_hints=CREATE_DIRECTION_TEMPLATES,
    )
    if llm_payload is not None:
        try:
            return AdvisorCreateIntakeResponse.model_validate(
                {
                    "mode": "candidate_choice",
                    "normalizedNeed": llm_payload["normalizedNeed"],
                    "candidates": _normalize_llm_candidates(
                        [
                            AdvisorCreateCandidate.model_validate(candidate)
                            for candidate in llm_payload["candidates"]
                        ]
                    ),
                }
            )
        except Exception:
            pass

    return AdvisorCreateIntakeResponse(
        mode="candidate_choice",
        normalizedNeed=f"用户需要一个更贴近“{query}”的新顾问方向。",
        candidates=_select_template_candidates(query),
    )
