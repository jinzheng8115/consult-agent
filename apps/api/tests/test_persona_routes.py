from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_list_personas_returns_ok():
    response = client.get("/api/personas")
    assert response.status_code == 200
    payload = response.json()
    assert len(payload["items"]) >= 10
    assert payload["items"][0]["slug"]
    assert "editable" in payload["items"][0]
    assert any(item["slug"] == "steve-jobs" for item in payload["items"])


def test_get_persona_detail_returns_skill_metadata():
    response = client.get("/api/personas/steve-jobs")
    assert response.status_code == 200
    assert response.json()["slug"] == "steve-jobs"
    assert response.json()["name"] == "Steve Jobs"
    assert "source_path" in response.json()
    assert response.json()["editable"] is False


def test_get_persona_detail_returns_404_for_missing_slug():
    response = client.get("/api/personas/does-not-exist")
    assert response.status_code == 404
