from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_sessions_route_returns_items():
    response = client.get("/api/sessions")
    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {
                "id": "sess_1",
                "title": "OpenAI vs Anthropic",
                "updatedAt": "2026-04-29T00:00:00Z",
            }
        ]
    }
