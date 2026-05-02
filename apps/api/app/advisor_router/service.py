from __future__ import annotations

from app.advisor_router.llm_router import route_with_llm
from app.advisor_router.profiles import list_advisor_profiles
from app.advisor_router.retriever import retrieve_candidates
from app.advisor_router.schemas import (
    DEFAULT_COMPARE_THRESHOLD,
    DEFAULT_MAX_AUTO_SWITCHES,
    DEFAULT_MIN_CONFIDENCE,
    CandidateAdvisor,
    RecommendedMode,
    RoutingDecision,
    RoutingMessage,
    RouteMode,
    SwitchType,
)
from app.llm.client import get_setting


def _float_setting(name: str, default: float) -> float:
    try:
        return float(get_setting(name, str(default)) or default)
    except (TypeError, ValueError):
        return default


def _int_setting(name: str, default: int) -> int:
    try:
        return int(get_setting(name, str(default)) or default)
    except (TypeError, ValueError):
        return default


def _router_mode() -> str:
    return (get_setting("ADVISOR_ROUTER_MODE", "hybrid") or "hybrid").lower()


def _profile_name(slug: str) -> str:
    for profile in list_advisor_profiles():
        if profile.slug == slug:
            return profile.name
    return slug


def _fallback_reason(candidate: CandidateAdvisor) -> str:
    name = _profile_name(candidate.slug)
    if candidate.reason and candidate.reason != "通用候选顾问":
        return f"根据问题语义，{name}最匹配：{candidate.reason}。"
    return f"根据问题语义，{name}是当前最合适的通用候选顾问。"


def _first_profile_slug() -> str:
    profiles = list_advisor_profiles()
    if profiles:
        return profiles[0].slug
    return "naval"


def _known_profile_slug(slug: str | None) -> str | None:
    if not slug:
        return None

    known_slugs = {profile.slug for profile in list_advisor_profiles()}
    if slug in known_slugs:
        return slug
    return None


def _empty_allow_list_decision(
    *,
    mode: RecommendedMode,
    current_persona_slug: str | None,
) -> RoutingDecision:
    primary_slug = _known_profile_slug(current_persona_slug) or _first_profile_slug()
    primary = CandidateAdvisor(
        slug=primary_slug,
        score=0.0,
        reason="候选顾问列表未匹配到可用顾问，使用安全兜底。",
    )
    compare_threshold = _float_setting(
        "ADVISOR_ROUTER_COMPARE_THRESHOLD",
        DEFAULT_COMPARE_THRESHOLD,
    )
    confidence = 0.0
    recommended_mode: RecommendedMode = mode
    if mode == "single" and confidence < compare_threshold:
        recommended_mode = "compare"

    return RoutingDecision(
        recommendedMode=recommended_mode,
        primaryAdvisorSlug=primary.slug,
        backupAdvisorSlugs=[],
        confidence=confidence,
        intent="semantic_fallback",
        reason=(
            "候选顾问范围未找到可路由对象，"
            f"已安全保留在{_profile_name(primary.slug)}。"
        ),
        shouldSwitch=False,
        switchType="none",
        candidates=[primary],
    )


def _fallback_decision(
    *,
    question: str,
    mode: RecommendedMode,
    route_mode: RouteMode,
    current_persona_slug: str | None,
    switch_count: int,
    candidate_persona_slugs: list[str] | None,
) -> RoutingDecision:
    candidates = retrieve_candidates(
        question,
        allowed_slugs=candidate_persona_slugs,
    )
    if not candidates and candidate_persona_slugs is not None:
        return _empty_allow_list_decision(
            mode=mode,
            current_persona_slug=current_persona_slug,
        )
    if not candidates:
        candidates = retrieve_candidates(question)

    primary = candidates[0]
    backups = [candidate.slug for candidate in candidates[1:3]]
    confidence = min(0.95, 0.45 + primary.score / 20)
    compare_threshold = _float_setting(
        "ADVISOR_ROUTER_COMPARE_THRESHOLD",
        DEFAULT_COMPARE_THRESHOLD,
    )
    min_confidence = _float_setting(
        "ADVISOR_ROUTER_MIN_CONFIDENCE",
        DEFAULT_MIN_CONFIDENCE,
    )
    max_auto_switches = _int_setting(
        "ADVISOR_ROUTER_MAX_AUTO_SWITCHES",
        DEFAULT_MAX_AUTO_SWITCHES,
    )

    recommended_mode: RecommendedMode = mode
    if mode == "single" and confidence < compare_threshold:
        recommended_mode = "compare"

    has_different_current = bool(
        current_persona_slug and current_persona_slug != primary.slug
    )
    should_switch = (
        has_different_current
        and route_mode == "adaptive"
        and switch_count < max_auto_switches
        and confidence >= min_confidence
    )

    switch_type: SwitchType = "none"
    if should_switch:
        switch_type = "auto"
    elif has_different_current and route_mode == "locked":
        switch_type = "suggest"

    return RoutingDecision(
        recommendedMode=recommended_mode,
        primaryAdvisorSlug=primary.slug,
        backupAdvisorSlugs=backups,
        confidence=round(confidence, 2),
        intent="semantic_fallback",
        reason=_fallback_reason(primary),
        shouldSwitch=should_switch,
        switchType=switch_type,
        candidates=candidates,
    )


def _apply_guardrails(
    decision: RoutingDecision,
    fallback: RoutingDecision,
    route_mode: RouteMode,
    current_persona_slug: str | None,
    switch_count: int,
) -> RoutingDecision:
    valid_slugs = {candidate.slug for candidate in fallback.candidates}
    if decision.primaryAdvisorSlug not in valid_slugs:
        return fallback

    min_confidence = _float_setting(
        "ADVISOR_ROUTER_MIN_CONFIDENCE",
        DEFAULT_MIN_CONFIDENCE,
    )
    if decision.confidence < min_confidence:
        return fallback

    max_auto_switches = _int_setting(
        "ADVISOR_ROUTER_MAX_AUTO_SWITCHES",
        DEFAULT_MAX_AUTO_SWITCHES,
    )

    backups: list[str] = []
    for slug in decision.backupAdvisorSlugs:
        if slug in valid_slugs and slug != decision.primaryAdvisorSlug and slug not in backups:
            backups.append(slug)
        if len(backups) == 2:
            break

    primary_differs = bool(
        current_persona_slug and current_persona_slug != decision.primaryAdvisorSlug
    )
    should_switch = False
    switch_type: SwitchType = "none"
    if primary_differs and route_mode == "locked":
        switch_type = "suggest"
    elif primary_differs and route_mode == "adaptive" and switch_count < max_auto_switches:
        should_switch = True
        switch_type = "auto"

    return decision.model_copy(
        update={
            "backupAdvisorSlugs": backups,
            "shouldSwitch": should_switch,
            "switchType": switch_type,
            "candidates": fallback.candidates,
        }
    )


def route_advisor(
    question: str,
    mode: RecommendedMode = "single",
    route_mode: RouteMode = "adaptive",
    current_persona_slug: str | None = None,
    initial_persona_slug: str | None = None,
    switch_count: int = 0,
    candidate_persona_slugs: list[str] | None = None,
    messages: list[RoutingMessage] | None = None,
) -> RoutingDecision:
    del initial_persona_slug

    fallback = _fallback_decision(
        question=question,
        mode=mode,
        route_mode=route_mode,
        current_persona_slug=current_persona_slug,
        switch_count=switch_count,
        candidate_persona_slugs=candidate_persona_slugs,
    )
    if _router_mode() == "rules" or (get_setting("LLM_PROVIDER", "stub") or "stub").lower() == "stub":
        return fallback

    try:
        decision = route_with_llm(
            question=question,
            candidates=fallback.candidates,
            profiles=list_advisor_profiles(),
            recent_messages=messages,
            model_override=get_setting("ADVISOR_ROUTER_LLM_MODEL") or None,
        )
    except Exception:
        return fallback

    if decision is None:
        return fallback

    return _apply_guardrails(
        decision=decision,
        fallback=fallback,
        route_mode=route_mode,
        current_persona_slug=current_persona_slug,
        switch_count=switch_count,
    )
