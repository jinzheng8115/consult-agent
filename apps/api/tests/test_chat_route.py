from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_chat_route_returns_message_payload():
    response = client.post(
        "/api/chat",
        json={
            "mode": "single_persona",
            "question": "费曼会怎么解释量子计算？",
            "personaSlugs": ["feynman"],
        },
    )
    assert response.status_code == 200
    assert "answer" in response.json()
    assert "classification" in response.json()
