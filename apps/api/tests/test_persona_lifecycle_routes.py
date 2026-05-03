import shutil
import uuid
import json

import pytest
from fastapi.testclient import TestClient

from app.advisor_builds import service as advisor_build_service
from app.advisor_builds.schemas import AdvisorBuildCreateRequest
from app.main import app
from app.personas.service import refresh_personas


client = TestClient(app)


def _clean_build_artifacts(build_id: str | None, slug: str | None) -> None:
    if build_id:
        shutil.rmtree(advisor_build_service.RUNTIME_DIR / build_id, ignore_errors=True)
    if slug:
        shutil.rmtree(
            advisor_build_service.CUSTOM_EXAMPLES_DIR / f"{slug}-perspective",
            ignore_errors=True,
        )
    refresh_personas()


@pytest.fixture
def published_persona(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "stub")

    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(
            name=f"Lifecycle Test Advisor {uuid.uuid4().hex[:8]}",
            use_case="长期主义与商业判断",
            notes="用于测试顾问生命周期接口。",
            categories=["商业", "长期主义"],
            best_for=["关键决策", "长期判断"],
            not_best_for=["医疗诊断", "法律意见"],
        )
    )
    advisor_build_service.run_advisor_build(created.id)
    advisor_build_service.publish_advisor_build(created.id)

    try:
        yield {"build_id": created.id, "slug": created.slug}
    finally:
        _clean_build_artifacts(created.id, created.slug)


def test_persona_quick_edit_updates_profile_summary(
    published_persona: dict[str, str],
) -> None:
    slug = published_persona["slug"]

    response = client.patch(
        f"/api/personas/{slug}",
        json={"summary": "更聚焦长期主义与商业判断。"},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["summary"] == "更聚焦长期主义与商业判断。"
    assert payload["profile"]["routerSummary"] == "更聚焦长期主义与商业判断。"

    list_response = client.get("/api/personas")
    assert list_response.status_code == 200
    items = {item["slug"]: item for item in list_response.json()["items"]}
    assert items[slug]["summary"] == "更聚焦长期主义与商业判断。"
    assert items[slug]["editable"] is True


def test_persona_rebuild_creates_new_build_job(
    published_persona: dict[str, str],
) -> None:
    slug = published_persona["slug"]
    rebuild_id = None

    try:
        response = client.post(f"/api/personas/{slug}/rebuild")

        assert response.status_code == 200
        payload = response.json()
        rebuild_id = payload["id"]
        assert payload["status"] == "queued"
        assert payload["slug"] == slug
    finally:
        _clean_build_artifacts(rebuild_id, None)


def test_persona_rebuild_accepts_long_quick_edited_summary(
    published_persona: dict[str, str],
) -> None:
    slug = published_persona["slug"]
    rebuild_id = None
    long_summary = "长期主义与商业判断。" * 20

    patch_response = client.patch(
        f"/api/personas/{slug}",
        json={"summary": long_summary},
    )

    assert patch_response.status_code == 200
    assert patch_response.json()["summary"] == long_summary[:300]

    try:
        rebuild_response = client.post(f"/api/personas/{slug}/rebuild")

        assert rebuild_response.status_code == 200
        payload = rebuild_response.json()
        rebuild_id = payload["id"]
        assert payload["status"] == "queued"
        assert payload["slug"] == slug
    finally:
        _clean_build_artifacts(rebuild_id, None)


def test_persona_rebuild_publish_overwrites_existing_persona(
    published_persona: dict[str, str],
) -> None:
    slug = published_persona["slug"]
    rebuild_id = None

    try:
        rebuild_response = client.post(f"/api/personas/{slug}/rebuild")
        assert rebuild_response.status_code == 200
        payload = rebuild_response.json()
        rebuild_id = payload["id"]
        assert payload["slug"] == slug

        advisor_build_service.run_advisor_build(rebuild_id)

        skill_path = advisor_build_service._artifact_path(rebuild_id, "SKILL.md")
        skill_text = skill_path.read_text(encoding="utf-8")
        skill_text = skill_text.replace(
            "## 身份卡",
            "## 身份卡\n\n**本次更新标记**：第二版重建覆盖测试。\n",
            1,
        )
        skill_path.write_text(skill_text, encoding="utf-8")

        profile_path = advisor_build_service._artifact_path(rebuild_id, "profile.json")
        profile_payload = json.loads(profile_path.read_text(encoding="utf-8"))
        profile_payload["summary"] = "第二版摘要：已覆盖原顾问。"
        profile_payload["routerSummary"] = "第二版摘要：已覆盖原顾问。"
        profile_path.write_text(
            json.dumps(profile_payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        publish_response = client.post(f"/api/advisor-builds/{rebuild_id}/publish")
        assert publish_response.status_code == 200
        assert publish_response.json()["slug"] == slug

        detail_response = client.get(f"/api/personas/{slug}")
        assert detail_response.status_code == 200
        detail = detail_response.json()
        assert detail["slug"] == slug
        assert detail["summary"] == "第二版摘要：已覆盖原顾问。"

        published_skill_path = (
            advisor_build_service.CUSTOM_EXAMPLES_DIR / f"{slug}-perspective" / "SKILL.md"
        )
        assert published_skill_path.exists()
        assert "第二版重建覆盖测试" in published_skill_path.read_text(encoding="utf-8")

        duplicate_dirs = list(
            advisor_build_service.CUSTOM_EXAMPLES_DIR.glob(f"{slug}*-perspective")
        )
        assert [item.name for item in duplicate_dirs] == [f"{slug}-perspective"]
    finally:
        _clean_build_artifacts(rebuild_id, None)


def test_persona_delete_archives_but_keeps_detail_lookup(
    published_persona: dict[str, str],
) -> None:
    slug = published_persona["slug"]

    response = client.delete(f"/api/personas/{slug}")

    assert response.status_code == 200
    archived = response.json()
    assert archived["profile"]["lifecycleState"] == "archived"
    assert archived["profile"]["archivedAt"]

    list_response = client.get("/api/personas")
    assert list_response.status_code == 200
    assert all(item["slug"] != slug for item in list_response.json()["items"])

    detail_response = client.get(f"/api/personas/{slug}")
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert detail["slug"] == slug
    assert detail["profile"]["lifecycleState"] == "archived"
