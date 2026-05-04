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
    rank: str = "alternative",
) -> AdvisorCreateCandidate:
    return AdvisorCreateCandidate(
        key=template.key,
        name=template.name,
        candidateType=template.candidateType,
        candidateRank=rank,
        coreLens=template.coreLens,
        whyFit=f"你的需求“{query}”与“{template.name}”的处理方式更接近。",
        limitations="这是待创建方向，不等于现成专家本人背书。",
        prefill=AdvisorCreatePrefill(
            name=template.name,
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

    return [
        _candidate_from_template(
            query,
            template,
            rank="primary" if index == 0 else "alternative",
        )
        for index, template in enumerate(selected)
    ]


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
