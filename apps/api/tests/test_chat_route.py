from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_chat_route_returns_framework_payload():
    response = client.post(
        "/api/chat",
        json={
            "mode": "single_persona",
            "question": "费曼会怎么解释量子计算？",
            "personaSlugs": ["feynman"],
        },
    )
    assert response.status_code == 200
    assert response.json() == {
        "classification": "framework",
        "usedRetrieval": False,
        "answer": "This is a placeholder chat response.",
        "retrieval": None,
    }


def test_chat_route_returns_retrieval_payload_for_fact_question():
    response = client.post(
        "/api/chat",
        json={
            "mode": "single_persona",
            "question": "OpenAI 的 CEO 是谁？",
            "personaSlugs": ["feynman"],
        },
    )
    assert response.status_code == 200
    assert response.json() == {
        "classification": "fact",
        "usedRetrieval": True,
        "answer": "This is a placeholder chat response.",
        "retrieval": {
            "summary": "Retrieved context for: OpenAI 的 CEO 是谁？",
            "sources": [],
        },
    }


def test_chat_route_returns_retrieval_payload_for_mixed_question():
    response = client.post(
        "/api/chat",
        json={
            "mode": "multi_persona",
            "question": "OpenAI 和 Anthropic 现在谁方向更对？",
            "personaSlugs": ["feynman", "steve-jobs"],
        },
    )
    assert response.status_code == 200
    assert response.json() == {
        "classification": "mixed",
        "usedRetrieval": True,
        "answer": "This is a placeholder chat response.",
        "retrieval": {
            "summary": "Retrieved context for: OpenAI 和 Anthropic 现在谁方向更对？",
            "sources": [],
        },
    }


def test_chat_route_rejects_empty_persona_slugs():
    response = client.post(
        "/api/chat",
        json={
            "mode": "single_persona",
            "question": "费曼会怎么解释量子计算？",
            "personaSlugs": [],
        },
    )
    assert response.status_code == 422
