import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture(autouse=True)
def use_stub_provider(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "stub")


@pytest.fixture(autouse=True)
def enable_advisor_creation(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")


def test_create_intake_route_requires_feature_flag(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "false")
    client = TestClient(create_app())

    response = client.post(
        "/api/advisor-create/intake",
        json={"query": "AI 增长顾问 - 面向 SaaS 产品", "creationType": "persona"},
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "创建顾问功能未启用，请在 .env 中设置 ADVISOR_CREATION_ENABLED=true。"


def test_create_intake_route_exposes_json_contract():
    client = TestClient(create_app())

    response = client.post(
        "/api/advisor-create/intake",
        json={"query": "我想找一个更会做投资判断的人", "creationType": "direction"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "candidate_choice"
    assert len(payload["candidates"]) >= 2


def test_create_intake_route_accepts_use_case_context():
    client = TestClient(create_app())

    response = client.post(
        "/api/advisor-create/intake",
        json={
            "query": "Jeff Cavaliere（油管健身博主）",
            "creationType": "persona",
            "useCase": "帮我设计训练计划",
            "notes": "希望更偏恢复和动作标准",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "direct_build"
    assert payload["prefill"]["name"] == "Jeff Cavaliere"
    assert payload["prefill"]["useCase"] == "帮我设计训练计划"
    assert payload["prefill"]["notes"] == "希望更偏恢复和动作标准"


def test_create_intake_route_accepts_persona_creation_type_for_direct_build():
    client = TestClient(create_app())

    response = client.post(
        "/api/advisor-create/intake",
        json={
            "query": "Jeff Cavaliere（油管健身博主）",
            "creationType": "persona",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "direct_build"
    assert payload["prefill"]["name"] == "Jeff Cavaliere"


def test_create_intake_route_accepts_direction_creation_type_with_ranked_candidates():
    client = TestClient(create_app())

    response = client.post(
        "/api/advisor-create/intake",
        json={
            "query": "我想找一个更会做投资判断的人",
            "creationType": "direction",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "candidate_choice"
    assert len(payload["candidates"]) >= 2
    assert payload["candidates"][0]["candidateRank"] == "primary"
    assert payload["candidates"][1]["candidateRank"] == "alternative"
