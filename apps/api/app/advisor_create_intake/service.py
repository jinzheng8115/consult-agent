from __future__ import annotations

import re

from app.advisor_create_intake.schemas import (
    AdvisorCreateCandidate,
    AdvisorCreateIntakeRequest,
    AdvisorCreateIntakeResponse,
    AdvisorCreatePrefill,
)
from app.advisor_create_intake.templates import CREATE_DIRECTION_TEMPLATES, CreateDirectionTemplate


def _looks_like_named_target(query: str) -> bool:
    if "顾问" in query or "视角" in query:
        return True
    if "（" in query and "）" in query:
        return True
    if re.fullmatch(r"[\u4e00-\u9fff·]{2,8}", query):
        return True
    if re.fullmatch(r"[A-Za-z][A-Za-z .'-]{1,30}", query):
        return True
    return False


def _build_direct_prefill(
    query: str,
    use_case: str | None,
    notes: str | None,
) -> AdvisorCreatePrefill:
    normalized_name = query.split("（", 1)[0].split("(", 1)[0].strip()
    return AdvisorCreatePrefill(
        name=normalized_name or query,
        useCase=use_case,
        notes=notes,
    )


def _candidate_from_template(
    query: str,
    template: CreateDirectionTemplate,
) -> AdvisorCreateCandidate:
    return AdvisorCreateCandidate(
        key=template.key,
        name=template.name,
        candidateType=template.candidateType,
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


def create_intake(payload: dict[str, object]) -> AdvisorCreateIntakeResponse:
    request = AdvisorCreateIntakeRequest.model_validate(payload)
    query = request.query
    if _looks_like_named_target(query):
        return AdvisorCreateIntakeResponse(
            mode="direct_build",
            normalizedQuery=query,
            prefill=_build_direct_prefill(query, request.useCase, request.notes),
        )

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

    return AdvisorCreateIntakeResponse(
        mode="candidate_choice",
        normalizedNeed=f"用户需要一个更贴近“{query}”的新顾问方向。",
        candidates=[_candidate_from_template(query, template) for template in selected],
    )
