from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_sessions_route_returns_items():
    response = client.get("/api/sessions")
    assert response.status_code == 200
    assert isinstance(response.json()["items"], list)
