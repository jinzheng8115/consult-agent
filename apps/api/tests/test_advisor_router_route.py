from fastapi.testclient import TestClient

from app.main import app
from app.personas.service import PersonaSummary


client = TestClient(app)


def _builtin_router_personas() -> list[PersonaSummary]:
    return [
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
            name="Andrej Karpathy",
            slug="andrej-karpathy",
            summary="AI 工程、模型训练与技术路线。",
        ),
        PersonaSummary(
            name="Paul Graham",
            slug="paul-graham",
            summary="创业、用户需求与增长建设。",
        ),
    ]


def test_router_route_returns_career_advisor(monkeypatch):
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "rules")
    monkeypatch.setattr(
        "app.advisor_router.profiles.list_personas",
        _builtin_router_personas,
    )

    response = client.post(
        "/api/router",
        json={
            "question": "我该不该换工作，长期方向怎么选？",
            "mode": "single",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["primaryAdvisorSlug"] == "naval"
    assert payload["recommendedMode"] in {"single", "compare"}
    assert payload["reason"]


def test_router_route_suggests_ai_advisor_for_locked_session(monkeypatch):
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "rules")
    monkeypatch.setattr(
        "app.advisor_router.profiles.list_personas",
        _builtin_router_personas,
    )

    response = client.post(
        "/api/router",
        json={
            "question": "AI 工程、模型训练、代码实现路线怎么选？",
            "mode": "single",
            "routeMode": "locked",
            "currentPersonaSlug": "naval",
            "switchCount": 0,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["primaryAdvisorSlug"] == "andrej-karpathy"
    assert payload["switchType"] in {"suggest", "none"}
