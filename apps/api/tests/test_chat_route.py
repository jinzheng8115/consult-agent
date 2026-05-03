import os
from types import SimpleNamespace
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.advisor_router.schemas import RoutingDecision
from app.main import app
from app.personas.service import PersonaSummary


client = TestClient(app)


def _force_stub_provider() -> None:
    os.environ["LLM_PROVIDER"] = "stub"
    os.environ["LLM_MODEL"] = "stub-advisor-v1"


def _patch_builtin_routing_personas(monkeypatch) -> None:
    personas = [
        PersonaSummary(
            name="Naval Ravikant",
            slug="naval",
            summary="长期选择、职业方向与人生策略。",
        ),
        PersonaSummary(
            name="Steve Jobs",
            slug="steve-jobs",
            summary="产品取舍、体验判断与品牌定位。",
        ),
        PersonaSummary(
            name="Paul Graham",
            slug="paul-graham",
            summary="创业、用户需求与增长建设。",
        ),
        PersonaSummary(
            name="Andrej Karpathy",
            slug="andrej-karpathy",
            summary="AI 工程、模型训练与技术路线。",
        ),
        PersonaSummary(
            name="Feynman",
            slug="feynman",
            summary="复杂概念解释与第一性理解。",
        ),
    ]
    persona_lookup = {
        persona.slug: SimpleNamespace(
            name=persona.name,
            slug=persona.slug,
            summary=persona.summary,
        )
        for persona in personas
    }
    monkeypatch.setattr("app.advisor_router.profiles.list_personas", lambda: personas)
    monkeypatch.setattr("app.chat.router.list_personas", lambda: personas)
    monkeypatch.setattr("app.chat.router.get_persona", lambda slug: persona_lookup.get(slug))


def test_chat_route_returns_framework_payload():
    _force_stub_provider()
    response = client.post(
        "/api/chat",
        json={
            "mode": "single_persona",
            "question": "费曼会怎么解释量子计算？",
            "personaSlugs": ["feynman"],
        },
    )
    assert response.status_code == 200
    assert response.json()["classification"] == "framework"
    assert response.json()["usedRetrieval"] is False
    assert isinstance(response.json()["answer"], str)
    assert response.json()["retrieval"] is None
    assert response.json()["model"] == "stub-advisor-v1"
    assert response.json()["usage"] == {
        "promptTokens": 0,
        "completionTokens": 0,
        "totalTokens": 0,
    }
    assert response.json()["activePersonaSlug"] == "feynman"
    assert response.json()["personaSwitched"] is False
    assert response.json()["suggestedPersonaSlug"] is None


def test_chat_route_returns_retrieval_payload_for_fact_question():
    _force_stub_provider()
    response = client.post(
        "/api/chat",
        json={
            "mode": "single_persona",
            "question": "OpenAI 的 CEO 是谁？",
            "personaSlugs": ["feynman"],
        },
    )
    assert response.status_code == 200
    assert response.json()["classification"] == "fact"
    assert response.json()["usedRetrieval"] is True
    assert isinstance(response.json()["answer"], str)
    assert response.json()["retrieval"] == {
        "summary": "Retrieved context for: OpenAI 的 CEO 是谁？",
        "sources": [],
    }
    assert response.json()["model"] == "stub-advisor-v1"
    assert response.json()["usage"] == {
        "promptTokens": 0,
        "completionTokens": 0,
        "totalTokens": 0,
    }
    assert response.json()["activePersonaSlug"] == "feynman"


def test_chat_route_returns_retrieval_payload_for_mixed_question():
    _force_stub_provider()
    response = client.post(
        "/api/chat",
        json={
            "mode": "multi_persona",
            "question": "OpenAI 和 Anthropic 现在谁方向更对？",
            "personaSlugs": ["feynman", "steve-jobs"],
        },
    )
    assert response.status_code == 200
    assert response.json()["classification"] == "mixed"
    assert response.json()["usedRetrieval"] is True
    assert isinstance(response.json()["answer"], str)
    assert response.json()["retrieval"] == {
        "summary": "Retrieved context for: OpenAI 和 Anthropic 现在谁方向更对？",
        "sources": [],
    }
    assert response.json()["model"] == "stub-advisor-v1"
    assert response.json()["usage"] == {
        "promptTokens": 0,
        "completionTokens": 0,
        "totalTokens": 0,
    }
    assert response.json()["activePersonaSlug"] == "feynman"


def test_chat_route_rejects_empty_persona_slugs():
    _force_stub_provider()
    response = client.post(
        "/api/chat",
        json={
            "mode": "single_persona",
            "question": "费曼会怎么解释量子计算？",
            "personaSlugs": [],
        },
    )
    assert response.status_code == 422


def test_chat_route_allows_browser_cors_preflight():
    response = client.options(
        "/api/chat",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "POST" in response.headers["access-control-allow-methods"]


def test_chat_route_allows_lan_cors_preflight():
    response = client.options(
        "/api/chat",
        headers={
            "Origin": "http://192.168.1.23:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://192.168.1.23:3000"
    assert "POST" in response.headers["access-control-allow-methods"]


def test_chat_route_surfaces_upstream_llm_errors():
    _force_stub_provider()
    with patch(
        "app.chat.router.generate_advisor_answer",
        side_effect=ValueError("LLM provider request failed with status 404"),
    ):
        response = client.post(
            "/api/chat",
            json={
                "mode": "single_persona",
                "question": "请给我一句建议",
                "personaSlugs": ["paul-graham"],
            },
        )

    assert response.status_code == 502
    assert response.json() == {
        "detail": "LLM provider request failed with status 404"
    }


def test_chat_route_generates_follow_up_suggestions_with_llm():
    _force_stub_provider()
    with patch(
        "app.chat.router.generate_follow_up_suggestions",
        return_value=[
            "你能帮我把这个 AI 硬件原型拆成 3 个验证步骤吗？",
            "这件事最应该先验证用户场景还是技术可行性？",
        ],
    ) as generator_mock:
        response = client.post(
            "/api/chat/follow-ups",
            json={
                "question": "我想做一个 AI 硬件原型",
                "advisorName": "Andrej Karpathy 思维操作系统",
                "advisorSummary": "适合帮你把 AI 产品想法拆成可验证原型。",
                "messages": [
                    {"role": "user", "text": "我想做一个 AI 硬件原型"},
                    {"role": "advisor", "text": "先动手构建一个最小可行的原型。"},
                ],
            },
        )

    assert response.status_code == 200
    assert response.json() == {
        "suggestions": [
            "你能帮我把这个 AI 硬件原型拆成 3 个验证步骤吗？",
            "这件事最应该先验证用户场景还是技术可行性？",
        ]
    }
    generator_mock.assert_called_once()
    assert generator_mock.call_args.kwargs["question"] == "我想做一个 AI 硬件原型"
    assert generator_mock.call_args.kwargs["advisor_name"] == "Andrej Karpathy 思维操作系统"


def test_chat_route_can_switch_persona_for_adaptive_session(monkeypatch):
    _force_stub_provider()
    _patch_builtin_routing_personas(monkeypatch)
    response = client.post(
        "/api/chat",
        json={
            "mode": "single_persona",
            "question": "我该不该换工作，长期方向怎么选？",
            "personaSlugs": ["steve-jobs"],
            "sessionContext": {
                "routeMode": "adaptive",
                "currentPersonaSlug": "steve-jobs",
                "initialPersonaSlug": "steve-jobs",
                "switchCount": 0,
                "messages": [
                    {"role": "user", "text": "我该不该换工作，长期方向怎么选？"},
                ],
            },
        },
    )

    assert response.status_code == 200
    assert response.json()["activePersonaSlug"] == "naval"
    assert response.json()["personaSwitched"] is True
    assert response.json()["switchReason"]


def test_chat_route_can_suggest_persona_for_locked_session(monkeypatch):
    _force_stub_provider()
    _patch_builtin_routing_personas(monkeypatch)
    response = client.post(
        "/api/chat",
        json={
            "mode": "single_persona",
            "question": "我该不该换工作，长期方向怎么选？",
            "personaSlugs": ["steve-jobs"],
            "sessionContext": {
                "routeMode": "locked",
                "currentPersonaSlug": "steve-jobs",
                "initialPersonaSlug": "steve-jobs",
                "switchCount": 0,
                "messages": [
                    {"role": "user", "text": "我该不该换工作，长期方向怎么选？"},
                ],
            },
        },
    )

    assert response.status_code == 200
    assert response.json()["activePersonaSlug"] == "steve-jobs"
    assert response.json()["personaSwitched"] is False
    assert response.json()["suggestedPersonaSlug"] == "naval"
    assert response.json()["suggestionReason"]


def test_chat_route_uses_route_advisor_auto_switch_decision():
    _force_stub_provider()
    with patch(
        "app.chat.router.route_advisor",
        return_value=RoutingDecision(
            recommendedMode="single",
            primaryAdvisorSlug="naval",
            backupAdvisorSlugs=[],
            confidence=0.93,
            intent="career",
            reason="这个问题更偏向长期职业选择，我帮你切到 Naval Ravikant 接着回答。",
            shouldSwitch=True,
            switchType="auto",
        ),
    ) as route_advisor_mock:
        response = client.post(
            "/api/chat",
            json={
                "mode": "single_persona",
                "question": "我现在该不该换工作",
                "personaSlugs": ["steve-jobs"],
                "sessionContext": {
                    "routeMode": "adaptive",
                    "currentPersonaSlug": "steve-jobs",
                    "initialPersonaSlug": "steve-jobs",
                    "switchCount": 0,
                    "messages": [
                        {
                            "role": "user",
                            "text": "我现在该不该换工作",
                            "personaSlug": "steve-jobs",
                            "personaName": "Steve Jobs",
                        },
                        {
                            "role": "advisor",
                            "text": "先看长期方向。",
                            "personaSlug": "steve-jobs",
                            "personaName": "Steve Jobs",
                        },
                    ],
                },
            },
        )

    assert response.status_code == 200
    assert response.json()["activePersonaSlug"] == "naval"
    assert response.json()["personaSwitched"] is True
    route_kwargs = route_advisor_mock.call_args.kwargs
    assert "steve-jobs" in route_kwargs["candidate_persona_slugs"]
    assert "naval" in route_kwargs["candidate_persona_slugs"]
    assert route_kwargs["messages"][0].role == "user"
    assert route_kwargs["messages"][0].text == "我现在该不该换工作"
    assert route_kwargs["messages"][0].personaSlug == "steve-jobs"
    assert route_kwargs["messages"][0].personaName == "Steve Jobs"
    assert route_kwargs["messages"][1].role == "advisor"
    assert route_kwargs["messages"][1].text == "先看长期方向。"
    assert route_kwargs["messages"][1].personaSlug == "steve-jobs"
    assert route_kwargs["messages"][1].personaName == "Steve Jobs"


def test_chat_route_stays_on_current_persona_when_route_advisor_keeps_primary():
    _force_stub_provider()
    with patch(
        "app.chat.router.route_advisor",
        return_value=RoutingDecision(
            recommendedMode="single",
            primaryAdvisorSlug="steve-jobs",
            backupAdvisorSlugs=[],
            confidence=0.84,
            intent="product",
            reason="当前顾问仍然适合回答。",
            shouldSwitch=False,
            switchType="none",
        ),
    ):
        response = client.post(
            "/api/chat",
            json={
                "mode": "single_persona",
                "question": "我现在该不该换工作",
                "personaSlugs": ["steve-jobs"],
                "sessionContext": {
                    "routeMode": "adaptive",
                    "currentPersonaSlug": "steve-jobs",
                    "initialPersonaSlug": "steve-jobs",
                    "switchCount": 0,
                    "messages": [
                        {"role": "user", "text": "我现在该不该换工作"},
                    ],
                },
            },
        )

    assert response.status_code == 200
    assert response.json()["activePersonaSlug"] == "steve-jobs"
    assert response.json()["personaSwitched"] is False
    assert response.json()["suggestedPersonaSlug"] is None


def test_chat_route_stays_when_route_decision_does_not_allow_switch_or_suggest():
    _force_stub_provider()
    with patch(
        "app.chat.router.route_advisor",
        return_value=RoutingDecision(
            recommendedMode="single",
            primaryAdvisorSlug="naval",
            backupAdvisorSlugs=[],
            confidence=0.6,
            intent="career",
            reason="这个问题也许更偏长期选择，但还不应该打断当前对话。",
            shouldSwitch=False,
            switchType="none",
        ),
    ):
        response = client.post(
            "/api/chat",
            json={
                "mode": "single_persona",
                "question": "我现在该不该换工作",
                "personaSlugs": ["steve-jobs"],
                "sessionContext": {
                    "routeMode": "adaptive",
                    "currentPersonaSlug": "steve-jobs",
                    "initialPersonaSlug": "steve-jobs",
                    "switchCount": 1,
                    "messages": [
                        {"role": "user", "text": "我现在该不该换工作"},
                    ],
                },
            },
        )

    assert response.status_code == 200
    assert response.json()["activePersonaSlug"] == "steve-jobs"
    assert response.json()["personaSwitched"] is False
    assert response.json()["suggestedPersonaSlug"] is None
