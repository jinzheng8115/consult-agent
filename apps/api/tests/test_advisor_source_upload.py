import shutil

from fastapi.testclient import TestClient

from app.main import app
from app.advisor_builds.source_store import SOURCE_UPLOAD_DIR


client = TestClient(app)


def test_upload_source_file_returns_source_id():
    response = client.post(
        "/api/advisor-sources/upload",
        files={
            "file": (
                "duan.txt",
                b"\xe6\xae\xb5\xe6\xb0\xb8\xe5\xb9\xb3 transcript",
                "text/plain",
            )
        },
    )

    try:
        assert response.status_code == 200
        payload = response.json()
        assert payload["items"][0]["sourceId"].startswith("src_")
        assert payload["items"][0]["kind"] == "uploaded_file"
    finally:
        if response.status_code == 200:
            payload = response.json()
            shutil.rmtree(SOURCE_UPLOAD_DIR / payload["items"][0]["sourceId"], ignore_errors=True)
