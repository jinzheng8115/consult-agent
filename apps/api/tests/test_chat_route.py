import os

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def _force_stub_provider() -> None:
    os.environ["LLM_PROVIDER"] = "stub"
    os.environ["LLM_MODEL"] = "stub-advisor-v1"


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
