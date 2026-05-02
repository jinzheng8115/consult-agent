from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_router_route_returns_career_advisor(monkeypatch):
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "rules")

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
