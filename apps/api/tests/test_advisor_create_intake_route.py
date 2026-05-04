from fastapi.testclient import TestClient

from app.main import create_app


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
