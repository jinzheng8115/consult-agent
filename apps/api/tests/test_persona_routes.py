from pathlib import Path
import sys

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app


client = TestClient(app)


def test_list_personas_returns_ok():
    response = client.get("/api/personas")
    assert response.status_code == 200
    assert isinstance(response.json()["items"], list)
