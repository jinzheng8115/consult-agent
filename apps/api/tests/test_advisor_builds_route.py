import shutil
from pathlib import Path

from fastapi.testclient import TestClient

from app.advisor_builds import service as advisor_build_service
from app.advisor_builds.profile import clean_string_list, fallback_profile, normalize_profile
from app.advisor_builds.schemas import AdvisorBuildCreateRequest, AdvisorBuildValidation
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


def test_advisor_build_route_requires_feature_flag(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "false")

    response = client.post(
        "/api/advisor-builds",
        json={"name": "测试顾问", "focus": "产品判断"},
    )

    assert response.status_code == 403


def test_advisor_build_can_generate_and_publish(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    build_id = None
    slug = None

    try:
        create_response = client.post(
            "/api/advisor-builds",
            json={
                "name": "Test Advisor",
                "focus": "产品判断",
                "use_case": "帮助用户做取舍",
                "notes": "回答要短，直接给下一步。",
            },
        )

        assert create_response.status_code == 200
        created = create_response.json()
        build_id = created["id"]
        slug = created["slug"]

        status_response = client.get(f"/api/advisor-builds/{build_id}")
        assert status_response.status_code == 200
        status = status_response.json()
        assert status["status"] == "needs_review"
        assert status["validation"]["ok"] is True
        assert "SKILL.md" not in status["profile_preview"]["routerSummary"]
        assert "不代表本人" in status["artifact_preview"]

        publish_response = client.post(f"/api/advisor-builds/{build_id}/publish")
        assert publish_response.status_code == 200
        published = publish_response.json()
        assert published["slug"] == slug
        assert Path(advisor_build_service.CUSTOM_EXAMPLES_DIR / f"{slug}-perspective" / "SKILL.md").exists()

        second_publish_response = client.post(f"/api/advisor-builds/{build_id}/publish")
        assert second_publish_response.status_code == 200
        assert second_publish_response.json()["slug"] == slug

        persona_response = client.get(f"/api/personas/{slug}")
        assert persona_response.status_code == 200
        assert persona_response.json()["slug"] == slug
    finally:
        _clean_build_artifacts(build_id, slug)


def test_advisor_build_accepts_name_only_creation(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    build_id = None
    slug = None

    try:
        create_response = client.post(
            "/api/advisor-builds",
            json={"name": "李想"},
        )

        assert create_response.status_code == 200
        created = create_response.json()
        build_id = created["id"]
        slug = created["slug"]

        status_response = client.get(f"/api/advisor-builds/{build_id}")
        assert status_response.status_code == 200
        status = status_response.json()

        assert status["status"] == "needs_review"
        assert status["validation"]["ok"] is True
        assert status["profile_preview"]["routerSummary"]
        assert status["profile_preview"]["bestFor"]
        assert status["profile_preview"]["notBestFor"]
        assert status["profile_preview"]["conversationStarters"]
        assert "不代表本人" in status["artifact_preview"]
    finally:
        _clean_build_artifacts(build_id, slug)


def test_advisor_build_generates_enhanced_profile_fields(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    build_id = None
    slug = None

    try:
        create_response = client.post(
            "/api/advisor-builds",
            json={
                "name": "AI 增长顾问",
                "focus": "AI 产品增长和留存优化",
                "use_case": "帮助产品团队判断增长优先级",
                "best_for": ["AI 产品增长", "用户留存", "商业化路径"],
                "not_best_for": ["法律意见", "医疗诊断"],
                "categories": ["产品", "增长"],
            },
        )
        assert create_response.status_code == 200
        created = create_response.json()
        build_id = created["id"]
        slug = created["slug"]

        status = client.get(f"/api/advisor-builds/{build_id}").json()
        profile = status["profile_preview"]

        assert profile["categories"] == ["产品", "增长"]
        assert "AI 产品增长" in profile["bestFor"]
        assert "法律意见" in profile["notBestFor"]
        assert "AI 产品增长" in profile["routingKeywords"]
        assert len(profile["conversationStarters"]) >= 2
        assert isinstance(profile["qualityWarnings"], list)
        assert status["validation"]["ok"] is True
        assert isinstance(status["validation"]["warnings"], list)
    finally:
        _clean_build_artifacts(build_id, slug)


def test_normalize_profile_preserves_request_hints_when_llm_supplies_values():
    profile = normalize_profile(
        {
            "routerSummary": "适合围绕企业 AI 转型提供建议。",
            "categories": ["战略"],
            "bestFor": ["企业转型"],
            "notBestFor": ["投资建议"],
            "routingKeywords": ["转型路线"],
            "conversationStarters": ["请帮我判断 AI 转型路线。"],
        },
        {
            "name": "AI 产品顾问",
            "focus": "AI 产品战略",
            "use_case": "帮助团队判断 AI 产品机会",
            "categories": ["产品", "AI"],
            "best_for": ["AI 产品规划", "MVP 取舍"],
            "not_best_for": ["法律意见", "医疗诊断"],
        },
    )

    assert profile["categories"][:2] == ["产品", "AI"]
    assert "战略" in profile["categories"]
    assert "AI 产品规划" in profile["bestFor"]
    assert "MVP 取舍" in profile["bestFor"]
    assert "企业转型" in profile["bestFor"]
    assert "法律意见" in profile["notBestFor"]
    assert "医疗诊断" in profile["notBestFor"]
    assert "投资建议" in profile["notBestFor"]
    assert "产品" in profile["routingKeywords"]
    assert "AI 产品规划" in profile["routingKeywords"]
    assert "法律意见" in profile["routingKeywords"]
    assert "AI 产品顾问" in profile["routingKeywords"]
    assert len(profile["routingKeywords"]) <= 12


def test_published_custom_advisor_can_be_routed_and_used(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "rules")
    build_id = None
    slug = None

    try:
        create_response = client.post(
            "/api/advisor-builds",
            json={
                "name": "AI Growth Advisor",
                "focus": "AI 产品增长和留存优化",
                "use_case": "帮助产品团队判断增长优先级",
                "best_for": ["AI 产品增长", "用户留存"],
                "categories": ["增长"],
            },
        )
        assert create_response.status_code == 200
        created = create_response.json()
        build_id = created["id"]
        slug = created["slug"]

        publish_response = client.post(f"/api/advisor-builds/{build_id}/publish")
        assert publish_response.status_code == 200

        persona_response = client.get(f"/api/personas/{slug}")
        assert persona_response.status_code == 200
        assert persona_response.json()["profile"]["bestFor"]

        route_response = client.post(
            "/api/router",
            json={
                "question": "我的 AI 产品留存低，增长优先级该怎么判断？",
                "mode": "single",
                "candidatePersonaSlugs": [slug],
            },
        )
        assert route_response.status_code == 200
        assert route_response.json()["primaryAdvisorSlug"] == slug

        chat_response = client.post(
            "/api/chat",
            json={
                "mode": "single_persona",
                "question": "我的 AI 产品留存低，应该先看什么？",
                "personaSlugs": [slug],
            },
        )
        assert chat_response.status_code == 200
        assert chat_response.json()["activePersonaSlug"] == slug
    finally:
        _clean_build_artifacts(build_id, slug)


def test_profile_quality_warnings_are_non_blocking(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "stub")

    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="Sparse Advisor", focus="泛咨询")
    )
    try:
        advisor_build_service.run_advisor_build(created.id)
        status = advisor_build_service.get_advisor_build(created.id)

        assert status is not None
        assert status.status == "needs_review"
        assert status.validation is not None
        assert status.validation.ok is True
        assert status.validation.warnings
        assert status.profile_preview is not None
        assert status.profile_preview["qualityWarnings"] == status.validation.warnings
    finally:
        _clean_build_artifacts(created.id, created.slug)


def test_profile_helpers_accept_strings_and_expand_best_for_fallback():
    assert clean_string_list("  单项场景  ", limit=3) == ["单项场景"]

    profile = fallback_profile(
        {
            "name": "Sparse Advisor",
            "focus": "泛咨询",
            "use_case": "帮助用户拆解问题",
        }
    )

    assert profile["bestFor"] == [
        "泛咨询",
        "帮助用户拆解问题",
        "Sparse Advisor相关问题分析",
    ]
    assert profile["categories"] == ["更多视角"]


def test_advisor_build_uses_deterministic_slug_for_chinese_names():
    first_slug = advisor_build_service._slugify("张三顾问")
    second_slug = advisor_build_service._slugify("张三顾问")

    assert first_slug == second_slug
    assert first_slug.startswith("advisor-")
    assert first_slug.replace("-", "").isascii()


def test_advisor_build_recovery_runs_pending_jobs(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    build_id = None
    slug = None

    try:
        created = advisor_build_service.create_advisor_build(
            AdvisorBuildCreateRequest(
                name="Recovery Advisor",
                focus="恢复测试",
            )
        )
        build_id = created.id
        slug = created.slug

        recovered = advisor_build_service.recover_pending_advisor_builds(run_inline=True)
        status = advisor_build_service.get_advisor_build(build_id)

        assert recovered >= 1
        assert status is not None
        assert status.status == "needs_review"
        assert status.validation is not None
        assert status.validation.ok is True
    finally:
        _clean_build_artifacts(build_id, slug)


def test_skill_validation_rejects_mismatched_frontmatter_name():
    markdown = """---
name: wrong-perspective
description: |
  测试顾问。
---

# Test Advisor · 思维操作系统

## 诚实边界

此 Skill 基于公开资料/用户输入生成，不代表本人观点。
"""
    validation = advisor_build_service._validate_skill(
        markdown,
        {
            "routerSummary": "测试",
            "expertise": ["测试"],
            "exampleQuestions": ["怎么测试？"],
        },
        slug="test-advisor",
    )

    assert validation.ok is False
    assert "frontmatter name 必须是 test-advisor-perspective。" in validation.errors


def test_repair_fallback_preserves_job_slug(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "stub")

    repaired = advisor_build_service._repair_skill_markdown(
        slug="stable-slug",
        skill_markdown="bad",
        validation=AdvisorBuildValidation(ok=False, errors=["bad"]),
        request_payload={"name": "中文顾问"},
        profile={
            "routerSummary": "测试",
            "expertise": ["测试"],
            "exampleQuestions": ["怎么测试？"],
        },
    )

    assert "name: stable-slug-perspective" in repaired
