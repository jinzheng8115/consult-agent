from app.advisor_router.llm_router import parse_llm_routing_decision
from app.advisor_router.profiles import list_advisor_profiles
from app.advisor_router.retriever import retrieve_candidates
from app.advisor_router.schemas import RoutingDecision, RoutingRequest
from app.advisor_router.service import route_advisor


def test_profile_list_strips_whitespace_and_keeps_stringable_values():
    from app.advisor_router.profiles import _profile_list

    profile = {
        "routingKeywords": [
            " AI 产品 ",
            2026,
            "",
            "   ",
            "商业化",
        ]
    }

    assert _profile_list(profile, "routingKeywords") == ["AI 产品", "2026", "商业化"]


def test_advisor_profiles_include_routing_metadata():
    profiles = list_advisor_profiles()
    naval = next(item for item in profiles if item.slug == "naval")

    assert "职业方向" in naval.expertise
    assert any("换工作" in question for question in naval.exampleQuestions)
    assert naval.routerSummary


def test_router_profiles_include_enhanced_profile_fields():
    profiles = list_advisor_profiles()
    jobs = next(item for item in profiles if item.slug == "steve-jobs")

    assert isinstance(jobs.categories, list)
    assert isinstance(jobs.bestFor, list)
    assert isinstance(jobs.notBestFor, list)
    assert isinstance(jobs.routingKeywords, list)
    assert isinstance(jobs.conversationStarters, list)


def test_routing_request_defaults_to_single_adaptive():
    request = RoutingRequest(question="我该不该换工作？")

    assert request.mode == "single"
    assert request.routeMode == "adaptive"
    assert request.currentPersonaSlug is None


def test_routing_decision_has_safe_defaults():
    decision = RoutingDecision(
        recommendedMode="single",
        primaryAdvisorSlug="naval",
        backupAdvisorSlugs=["munger", "taleb"],
        confidence=0.86,
        intent="career_decision",
        reason="这个问题更偏长期选择。",
    )

    assert decision.shouldSwitch is False
    assert decision.switchType == "none"


def test_parse_llm_routing_decision_accepts_strict_json():
    decision = parse_llm_routing_decision(
        '{"recommendedMode":"single","primaryAdvisorSlug":"naval","backupAdvisorSlugs":["munger"],"confidence":0.88,"intent":"career","reason":"更偏职业长期选择。","shouldSwitch":false,"switchType":"none"}'
    )

    assert decision is not None
    assert decision.primaryAdvisorSlug == "naval"
    assert decision.confidence == 0.88


def test_parse_llm_routing_decision_rejects_bad_json():
    assert parse_llm_routing_decision("not json") is None


def test_parse_llm_routing_decision_rejects_embedded_json():
    text = '解释 {"recommendedMode":"single","primaryAdvisorSlug":"naval","backupAdvisorSlugs":[],"confidence":0.9,"intent":"career","reason":"理由","shouldSwitch":false,"switchType":"none"} extra'
    assert parse_llm_routing_decision(text) is None


def test_retrieve_candidates_prefers_career_advisors():
    candidates = retrieve_candidates("我想换工作但又担心风险，应该怎么判断？")
    slugs = [item.slug for item in candidates[:3]]

    assert "naval" in slugs
    assert "munger" in slugs or "taleb" in slugs


def test_retrieve_candidates_uses_routing_keywords(monkeypatch):
    from app.advisor_router.profiles import AdvisorRouterProfile

    monkeypatch.setattr(
        "app.advisor_router.retriever.list_advisor_profiles",
        lambda: [
            AdvisorRouterProfile(
                name="AI 增长顾问",
                slug="ai-growth-advisor",
                summary="适合 AI 产品增长。",
                routerSummary="适合围绕 AI 产品增长、留存和商业化提供建议。",
                expertise=["产品增长"],
                exampleQuestions=["AI 产品留存低怎么办？"],
                categories=["产品", "增长"],
                bestFor=["AI 产品增长", "用户留存"],
                notBestFor=["医疗诊断"],
                routingKeywords=["AI 产品", "留存", "商业化"],
                conversationStarters=["我的 AI 产品留存低，该先改哪里？"],
            ),
            AdvisorRouterProfile(
                name="通用顾问",
                slug="generic-advisor",
                summary="适合通用问题。",
                routerSummary="适合通用问题。",
            ),
        ],
    )

    candidates = retrieve_candidates("我的 AI 产品留存低，商业化该怎么做？")

    assert candidates[0].slug == "ai-growth-advisor"
    assert candidates[0].score > candidates[1].score
    assert "路由关键词" in candidates[0].reason or "适用场景" in candidates[0].reason


def test_retrieve_candidates_demotes_not_best_for_even_with_positive_matches(monkeypatch):
    from app.advisor_router.profiles import AdvisorRouterProfile

    monkeypatch.setattr(
        "app.advisor_router.retriever.list_advisor_profiles",
        lambda: [
            AdvisorRouterProfile(
                name="AI 产品顾问",
                slug="ai-product-advisor",
                summary="适合 AI 产品增长。",
                routerSummary="适合围绕 AI 产品增长、留存和商业化提供建议。",
                expertise=["AI 产品"],
                exampleQuestions=["AI 产品法律风险怎么判断？"],
                categories=["产品", "AI"],
                bestFor=["AI 产品规划", "用户留存", "商业化"],
                notBestFor=["法律意见"],
                routingKeywords=["AI 产品", "AI", "产品", "法律风险"],
                conversationStarters=["我的 AI 产品留存低，该先改哪里？"],
            ),
            AdvisorRouterProfile(
                name="边界判断顾问",
                slug="boundary-advisor",
                summary="适合合规边界判断。",
                routerSummary="适合识别产品、合规和法律意见边界，并建议找专业人士。",
                expertise=["合规边界", "风险识别"],
                exampleQuestions=["这个问题需要法律意见吗？"],
                categories=["合规", "风险"],
                bestFor=["法律意见边界判断", "风险识别"],
                notBestFor=[],
                routingKeywords=["法律意见", "合规", "边界"],
                conversationStarters=["这个产品问题是否需要专业法律意见？"],
            ),
        ],
    )

    candidates = retrieve_candidates("我的 AI 产品涉及法律意见，商业化该怎么做？")
    demoted = next(item for item in candidates if item.slug == "ai-product-advisor")

    assert candidates[0].slug != "ai-product-advisor"
    assert "命中不适合场景" in demoted.reason


def test_llm_router_prompt_includes_enhanced_fields():
    from app.advisor_router.llm_router import build_llm_router_prompt
    from app.advisor_router.profiles import AdvisorRouterProfile
    from app.advisor_router.schemas import CandidateAdvisor

    prompt = build_llm_router_prompt(
        question="我的 AI 产品留存低怎么办？",
        candidates=[
            CandidateAdvisor(slug="ai-growth-advisor", score=9.0, reason="test")
        ],
        profiles=[
            AdvisorRouterProfile(
                name="AI 增长顾问",
                slug="ai-growth-advisor",
                summary="适合 AI 产品增长。",
                routerSummary="适合围绕 AI 产品增长、留存和商业化提供建议。",
                expertise=["产品增长"],
                exampleQuestions=["AI 产品留存低怎么办？"],
                categories=["产品", "增长"],
                bestFor=["AI 产品增长", "用户留存"],
                notBestFor=["医疗诊断"],
                routingKeywords=["AI 产品", "留存", "商业化"],
                conversationStarters=["我的 AI 产品留存低，该先改哪里？"],
            )
        ],
        recent_messages=None,
    )

    user_content = prompt[1]["content"]
    assert "categories=产品、增长" in user_content
    assert "bestFor=AI 产品增长、用户留存" in user_content
    assert "notBestFor=医疗诊断" in user_content
    assert "routingKeywords=AI 产品、留存、商业化" in user_content


def test_route_advisor_returns_compare_when_confidence_is_low(monkeypatch):
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "rules")
    monkeypatch.setenv("ADVISOR_ROUTER_COMPARE_THRESHOLD", "0.99")

    decision = route_advisor(
        question="我现在有点乱，想听听不同角度。",
        mode="single",
    )

    assert decision.recommendedMode == "compare"
    assert decision.primaryAdvisorSlug
    assert 0 <= decision.confidence <= 1
    assert decision.reason


def test_route_advisor_uses_candidate_override(monkeypatch):
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "rules")

    decision = route_advisor(
        question="模型训练和 AI 工程路线怎么选？",
        mode="single",
        candidate_persona_slugs=["andrej-karpathy", "naval"],
    )

    assert decision.primaryAdvisorSlug == "andrej-karpathy"


def test_route_advisor_falls_back_when_llm_confidence_is_low(monkeypatch):
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "hybrid")
    monkeypatch.setenv("LLM_PROVIDER", "openai")

    def fake_llm_decision(**kwargs):
        from app.advisor_router.schemas import RoutingDecision

        return RoutingDecision(
            recommendedMode="single",
            primaryAdvisorSlug="trump",
            backupAdvisorSlugs=[],
            confidence=0.2,
            intent="low_confidence",
            reason="低置信度测试。",
        )

    monkeypatch.setattr("app.advisor_router.service.route_with_llm", fake_llm_decision)
    decision = route_advisor("我该不该换工作？", mode="single")

    assert decision.primaryAdvisorSlug != "trump"


def test_route_advisor_uses_get_setting_for_llm_provider(monkeypatch):
    calls = {"llm": 0}

    def fake_get_setting(key, default=None):
        if key == "LLM_PROVIDER":
            return "openai"
        if key == "ADVISOR_ROUTER_MODE":
            return "hybrid"
        if key == "ADVISOR_ROUTER_LLM_MODEL":
            return None
        return default

    def fake_llm_decision(**kwargs):
        from app.advisor_router.schemas import RoutingDecision

        calls["llm"] += 1
        return RoutingDecision(
            recommendedMode="single",
            primaryAdvisorSlug="naval",
            backupAdvisorSlugs=[],
            confidence=0.9,
            intent="career",
            reason="LLM route",
        )

    monkeypatch.setattr("app.advisor_router.service.get_setting", fake_get_setting)
    monkeypatch.setattr("app.advisor_router.service.route_with_llm", fake_llm_decision)
    decision = route_advisor("我该不该换工作？", mode="single")

    assert calls["llm"] == 1
    assert decision.primaryAdvisorSlug == "naval"


def test_route_advisor_uses_get_setting_for_numeric_router_settings(monkeypatch):
    def fake_get_setting(key, default=None):
        settings = {
            "ADVISOR_ROUTER_MODE": "rules",
            "ADVISOR_ROUTER_COMPARE_THRESHOLD": "0.99",
            "ADVISOR_ROUTER_MIN_CONFIDENCE": "0.1",
            "ADVISOR_ROUTER_MAX_AUTO_SWITCHES": "0",
        }
        return settings.get(key, default)

    monkeypatch.setattr("app.advisor_router.service.get_setting", fake_get_setting)
    decision = route_advisor(
        question="我现在有点乱，想听听不同角度。",
        mode="single",
        current_persona_slug="munger",
        route_mode="adaptive",
    )

    assert decision.recommendedMode == "compare"
    assert decision.shouldSwitch is False


def test_route_advisor_does_not_bypass_empty_candidate_override(monkeypatch):
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "rules")

    decision = route_advisor(
        question="模型训练和 AI 工程路线怎么选？",
        mode="single",
        current_persona_slug="naval",
        candidate_persona_slugs=[],
    )

    assert decision.primaryAdvisorSlug == "naval"


def test_route_advisor_rejects_invalid_current_persona_for_empty_candidates(monkeypatch):
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "rules")
    decision = route_advisor(
        question="模型训练和 AI 工程路线怎么选？",
        mode="single",
        current_persona_slug="missing-current",
        candidate_persona_slugs=[],
    )
    assert decision.primaryAdvisorSlug != "missing-current"


def test_route_advisor_does_not_bypass_invalid_candidate_override(monkeypatch):
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "rules")

    decision = route_advisor(
        question="模型训练和 AI 工程路线怎么选？",
        mode="single",
        current_persona_slug="naval",
        candidate_persona_slugs=["missing-slug"],
    )

    assert decision.primaryAdvisorSlug == "naval"


def test_retrieve_candidate_reason_is_stable():
    first = retrieve_candidates("我想换工作但又担心风险，应该怎么判断？")
    second = retrieve_candidates("我想换工作但又担心风险，应该怎么判断？")

    assert first[0].reason == second[0].reason


def test_retrieve_candidates_uses_stable_slug_order_for_equal_scores():
    candidates = retrieve_candidates(
        "完全没有命中的问题",
        allowed_slugs=["naval", "andrej-karpathy"],
    )

    assert [item.slug for item in candidates] == ["andrej-karpathy", "naval"]
