from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_list_personas_returns_ok():
    response = client.get("/api/personas")
    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {
                "name": "Steve Jobs",
                "slug": "steve-jobs",
                "summary": "Product advisor",
            }
        ]
    }
