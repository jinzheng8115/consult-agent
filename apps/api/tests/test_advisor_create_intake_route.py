import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture(autouse=True)
def use_stub_provider(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "stub")


def test_create_intake_route_exposes_json_contract():
    client = TestClient(create_app())

    response = client.post(
        "/api/advisor-create/intake",
        json={"query": "我想找一个更会做投资判断的人"},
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
