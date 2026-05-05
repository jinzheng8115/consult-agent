import shutil
import json
from pathlib import Path

from fastapi.testclient import TestClient
from app.agent_runtime.artifacts import ArtifactStore, utc_now
from app.agent_runtime.schemas import RuntimeContext, RuntimeJob

from app.advisor_builds import service as advisor_build_service
from app.advisor_builds.prompts import (
    SKILL_PROMPT_GUARDRAILS,
    SYSTEM_GUARDRAIL_GROUPS,
    USER_GUARDRAIL_GROUPS,
)
from app.advisor_builds import workflow as advisor_build_workflow
from app.advisor_builds.prompts import build_skill_messages
from app.advisor_builds.profile import clean_string_list, fallback_profile, normalize_profile
from app.advisor_builds.schemas import AdvisorBuildCreateRequest, AdvisorBuildValidation
from app.main import app
from app.personas.service import get_persona, refresh_personas


client = TestClient(app)


def _clean_build_artifacts(build_id: str | None, slug: str | None) -> None:
    if build_id:
        shutil.rmtree(advisor_build_service.RUNTIME_DIR / build_id, ignore_errors=True)
    if slug:
        persona = get_persona(slug)
        if persona is not None and persona.source_path.startswith("examples/custom/"):
            shutil.rmtree(
                advisor_build_service.REPO_ROOT / Path(persona.source_path).parent,
                ignore_errors=True,
            )
        shutil.rmtree(
            advisor_build_service.CUSTOM_EXAMPLES_DIR / f"{slug}-perspective",
            ignore_errors=True,
        )
    refresh_personas()


def _published_skill_dir_for_slug(slug: str) -> Path | None:
    persona = get_persona(slug)
    if persona is not None and persona.source_path.startswith("examples/custom/"):
        return advisor_build_service.REPO_ROOT / Path(persona.source_path).parent

    for directory in advisor_build_service.CUSTOM_EXAMPLES_DIR.glob("*-perspective"):
        profile_path = directory / "profile.json"
        if not profile_path.exists():
            continue
        try:
            payload = json.loads(profile_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            continue
        if isinstance(payload, dict) and str(payload.get("slug") or "").strip() == slug:
            return directory
    return None


def test_build_skill_messages_includes_source_leakage_guardrails():
    messages = build_skill_messages(
        slug="test-advisor",
        request_payload={
            "name": "测试顾问",
            "focus": "产品判断",
            "use_case": "帮助用户做取舍",
            "notes": "回答要短，先澄清边界。",
        },
        research_summary="调研摘要",
        research_signals={"qualityTier": "weak"},
        research_score={"overallTier": "weak"},
        research_sources=[
            {
                "kind": "web",
                "title": "示例来源",
                "url": "https://example.com/source",
                "status": "ok",
                "selected": True,
            }
        ],
        profile={"routerSummary": "适合帮助用户做产品判断。"},
        template="# 模板参考",
        extraction="抽取方法",
    )

    system_prompt = messages[0]["content"]
    user_prompt = messages[1]["content"]

    expected_system_rules = [
        rule
        for group in SYSTEM_GUARDRAIL_GROUPS
        for rule in SKILL_PROMPT_GUARDRAILS[group]
    ]
    expected_user_rules = [
        rule
        for group in USER_GUARDRAIL_GROUPS
        for rule in SKILL_PROMPT_GUARDRAILS[group]
    ]

    for rule in expected_system_rules:
        assert rule in system_prompt

    for rule in expected_user_rules:
        assert rule in user_prompt


def test_profile_generation_prefers_distilled_models_for_routing_keywords():
    profile = normalize_profile(
        {"routingKeywords": []},
        {"name": "段永平", "focus": "投资判断"},
        research_signals={"routingKeywordHints": []},
        research_score={"overallTier": "strong"},
        distillation_summary={"coreMentalModels": ["长期主义", "能力圈"]},
    )

    assert "长期主义" in profile["routingKeywords"]


def test_advisor_build_route_requires_feature_flag(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "false")

    response = client.post(
        "/api/advisor-builds",
        json={"name": "测试顾问", "focus": "产品判断"},
    )

    assert response.status_code == 403


def test_advisor_build_route_rejects_blank_name(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")

    response = client.post(
        "/api/advisor-builds",
        json={"name": "   ", "focus": "产品判断"},
    )

    assert response.status_code == 422


def test_create_build_accepts_source_ids_and_source_texts(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")

    response = client.post(
        "/api/advisor-builds",
        json={
            "name": "段永平",
            "source_ids": ["src_demo_1"],
            "source_texts": ["这是一段我手工粘贴的一手访谈摘要。"],
        },
    )

    assert response.status_code == 200
    created = response.json()
    build_id = created["id"]
    job = advisor_build_service._STORE.read_job(build_id)
    request_payload = job.request if isinstance(job.request, dict) else {}

    try:
        assert request_payload["source_ids"] == ["src_demo_1"]
        assert request_payload["source_texts"] == ["这是一段我手工粘贴的一手访谈摘要。"]
    finally:
        _clean_build_artifacts(build_id, created["slug"])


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


def test_public_figure_build_generates_research_artifacts(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    monkeypatch.setattr(
        advisor_build_workflow,
        "execute_research_plan",
        lambda request_payload, plan: {"sources": [], "extractions": []},
    )
    build_id = None
    slug = None

    try:
        response = client.post("/api/advisor-builds", json={"name": "段永平"})

        assert response.status_code == 200
        created = response.json()
        build_id = created["id"]
        slug = created["slug"]

        status = client.get(f"/api/advisor-builds/{build_id}").json()

        assert status["profile_preview"] is not None
        assert status["research_preview"] is not None
        assert status["research_preview"]["mode"] == "public_figure"
        assert status["research_preview"]["qualityTier"] == "weak"
        assert status["research_preview"]["sourceCount"] == 0
        assert status["research_preview"]["score"] is not None
        assert status["research_preview"]["score"]["overallTier"] == "weak"
        assert len(status["sources"]) >= 2
        assert "research-summary.md" in status["research_preview"]["artifacts"]
        assert Path(
            advisor_build_service._artifact_path(build_id, "research-summary.md")
        ).exists()
        assert Path(
            advisor_build_service._artifact_path(build_id, "research-sources.json")
        ).exists()
        assert Path(
            advisor_build_service._artifact_path(build_id, "research-extractions.json")
        ).exists()
        assert Path(
            advisor_build_service._artifact_path(build_id, "research-signals.json")
        ).exists()
        assert Path(
            advisor_build_service._artifact_path(build_id, "research-score.json")
        ).exists()
    finally:
        _clean_build_artifacts(build_id, slug)


def test_build_status_exposes_enriched_sources_instead_of_intake_only(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    build_id = None
    slug = None

    monkeypatch.setattr(
        advisor_build_workflow,
        "fetch_url_text",
        lambda url, max_source_chars=advisor_build_workflow.MAX_SOURCE_CHARS: (
            "<html><title>参考资料</title><body>人物访谈与方法论总结</body></html>"
        ),
    )
    monkeypatch.setattr(
        advisor_build_workflow,
        "execute_research_plan",
        lambda request_payload, plan: {"sources": [], "extractions": []},
    )

    try:
        response = client.post(
            "/api/advisor-builds",
            json={
                "name": "段永平",
                "reference_urls": ["https://example.com/research"],
            },
        )

        assert response.status_code == 200
        created = response.json()
        build_id = created["id"]
        slug = created["slug"]

        status = client.get(f"/api/advisor-builds/{build_id}").json()

        assert status["research_preview"] is not None
        assert status["research_preview"]["sourceCount"] == 1
        assert len(status["sources"]) >= 3
        assert any(source["url"] == "https://example.com/research" for source in status["sources"])
        assert any(
            str(source["url"]).startswith("local://heuristic")
            for source in status["sources"]
        )
    finally:
        _clean_build_artifacts(build_id, slug)


def test_public_figure_build_merges_executor_sources_with_heuristic_preview(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    build_id = None
    slug = None

    monkeypatch.setattr(
        advisor_build_workflow,
        "execute_research_plan",
        lambda request_payload, plan: {
            "sources": [
                {
                    "id": "src_1",
                    "url": "https://example.com/duan",
                    "title": "段永平访谈",
                    "sourceType": "web",
                    "credibility": "medium",
                    "status": "ok",
                    "selected": True,
                    "summary": "段永平强调长期主义和能力圈。",
                }
            ],
            "extractions": [
                {
                    "sourceId": "src_1",
                    "beliefs": ["长期主义"],
                    "patterns": ["判断时先看能力圈"],
                    "tone": ["克制"],
                    "cases": [],
                    "limits": [],
                    "supportingSnippets": ["长期主义和能力圈。"],
                    "sourceQualityNotes": [],
                }
            ],
        },
    )

    try:
        response = client.post("/api/advisor-builds", json={"name": "段永平"})

        assert response.status_code == 200
        created = response.json()
        build_id = created["id"]
        slug = created["slug"]

        status = client.get(f"/api/advisor-builds/{build_id}").json()

        assert status["research_preview"] is not None
        assert status["research_preview"]["sourceCount"] == 1
        assert status["research_preview"]["score"] is not None
        assert status["research_preview"]["score"]["overallTier"] == "medium"
        assert any(source["url"] == "https://example.com/duan" for source in status["sources"])
        assert any(
            str(source["url"]).startswith("local://heuristic") for source in status["sources"]
        )
        assert Path(
            advisor_build_service._artifact_path(build_id, "research-extractions.json")
        ).exists()
        assert Path(
            advisor_build_service._artifact_path(build_id, "research-score.json")
        ).exists()
    finally:
        _clean_build_artifacts(build_id, slug)


def test_build_status_route_exposes_research_plan_and_score(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "stub")

    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="研究型顾问", use_case="验证 research status contract")
    )

    try:
        advisor_build_service._STORE.write_artifact_json(
            created.id,
            "research-signals.json",
            {
                "mode": "public_figure",
                "qualityTier": "strong",
                "sourceCount": 2,
            },
        )
        advisor_build_service._STORE.write_artifact_json(
            created.id,
            "research-plan.json",
            {
                "advisorType": "public_figure",
                "slots": ["identity", "beliefs", "tone"],
                "publicWebEnabled": True,
            },
        )
        advisor_build_service._STORE.write_artifact_json(
            created.id,
            "research-score.json",
            {
                "overallTier": "strong",
                "coverageScore": 0.9,
                "sourceQualityScore": 0.8,
                "consistencyScore": 0.85,
                "specificityScore": 0.9,
                "hallucinationRisk": 0.2,
                "warnings": [],
            },
        )

        response = client.get(f"/api/advisor-builds/{created.id}")

        assert response.status_code == 200
        status = response.json()
        assert status["research_preview"] is not None
        assert status["research_preview"]["mode"] == "public_figure"
        assert status["research_preview"]["qualityTier"] == "strong"
        assert status["research_preview"]["sourceCount"] == 2
        assert status["research_preview"]["plan"]["advisorType"] == "public_figure"
        assert status["research_preview"]["score"]["overallTier"] == "strong"
        assert "research-plan.json" in status["research_preview"]["artifacts"]
        assert "research-score.json" in status["research_preview"]["artifacts"]
    finally:
        _clean_build_artifacts(created.id, created.slug)


def test_build_status_exposes_slot_summary_and_distillation_summary(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")

    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="段永平", use_case="验证 distillation status contract")
    )

    try:
        advisor_build_service._STORE.write_artifact_json(
            created.id,
            "slot-summary.json",
            {"completedSlots": ["writings"], "degradedSlots": ["timeline"]},
        )
        advisor_build_service._STORE.write_artifact_json(
            created.id,
            "distillation-summary.json",
            {"coreMentalModels": ["长期主义"]},
        )

        response = client.get(f"/api/advisor-builds/{created.id}")

        assert response.status_code == 200
        status = response.json()
        assert status["slot_summary"]["completedSlots"] == ["writings"]
        assert status["distillation_summary"]["coreMentalModels"] == ["长期主义"]
    finally:
        _clean_build_artifacts(created.id, created.slug)


def test_workflow_writes_source_manifest_and_slot_plan(tmp_path):
    store = ArtifactStore(tmp_path / "runtime")
    build_id = "ab_slot_plan_test"
    store.create_build_dirs(build_id)
    job = RuntimeJob(
        id=build_id,
        status="running",
        name="段永平",
        slug="duan-yong-ping",
        current_step="intake",
        error=None,
        request={"name": "段永平", "source_texts": ["一手摘要"]},
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    store.write_job(job)
    workflow = advisor_build_workflow.AdvisorBuildWorkflow(
        store=store,
        template_path=tmp_path / "template.md",
        extraction_framework_path=tmp_path / "framework.md",
        max_source_chars=2048,
    )
    context = RuntimeContext(build_id=build_id, job=job)

    workflow.source_ingest(context)
    workflow.advisor_classify(context)
    workflow.research_plan(context)

    source_manifest = store.read_artifact_json(build_id, "source-manifest.json")
    slot_plan = store.read_artifact_json(build_id, "slot-plan.json")

    assert source_manifest == {
        "items": [{"kind": "source_text", "text": "一手摘要", "priority": 2}]
    }
    assert slot_plan is not None
    assert slot_plan["advisorType"] == "public_figure"
    assert slot_plan["localSourceCount"] == 1
    assert [slot["key"] for slot in slot_plan["slots"]] == [
        "writings",
        "conversations",
        "expression_dna",
        "external_views",
        "decisions",
        "timeline",
    ]


def test_workflow_distill_writes_slot_and_distillation_summaries(tmp_path):
    store = ArtifactStore(tmp_path / "runtime")
    build_id = "ab_distill_test"
    store.create_build_dirs(build_id)
    job = RuntimeJob(
        id=build_id,
        status="running",
        name="段永平",
        slug="duan-yong-ping",
        current_step="research_summarize",
        error=None,
        request={"name": "段永平"},
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    store.write_job(job)
    store.write_artifact_text(build_id, "advisor-mode.txt", "public_figure")
    store.write_artifact_json(
        build_id,
        "slot-plan.json",
        {
            "advisorType": "public_figure",
            "slots": [
                {"key": "writings", "enabled": True},
                {"key": "timeline", "enabled": True},
            ],
        },
    )
    slot_results_dir = store.build_dir(build_id) / "slot-results"
    slot_results_dir.mkdir(parents=True, exist_ok=True)
    (slot_results_dir / "writings.json").write_text(
        json.dumps(
            {
                "slot": "writings",
                "status": "ok",
                "highlights": ["长期主义", "能力圈"],
                "sources": [],
                "extractions": [],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    workflow = advisor_build_workflow.AdvisorBuildWorkflow(
        store=store,
        template_path=tmp_path / "template.md",
        extraction_framework_path=tmp_path / "framework.md",
        max_source_chars=2048,
    )

    workflow.distill(RuntimeContext(build_id=build_id, job=job))

    slot_summary = store.read_artifact_json(build_id, "slot-summary.json")
    distillation_summary = store.read_artifact_json(build_id, "distillation-summary.json")

    assert slot_summary == {
        "completedSlots": ["writings"],
        "degradedSlots": ["timeline"],
    }
    assert distillation_summary["coreMentalModels"] == ["长期主义", "能力圈"]


def test_build_status_route_exposes_darwin_preview(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "stub")

    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="Darwin 状态顾问", use_case="验证 darwin status contract")
    )

    try:
        advisor_build_service._STORE.write_artifact_json(
            created.id,
            "darwin-lite.json",
            {
                "enabled": True,
                "threshold": 78,
                "provider": "openai",
                "attempted": True,
                "applied": True,
                "reason": "score_improved",
                "before": {
                    "mode": "darwin_lite_static",
                    "overallScore": 61,
                    "weakestDimensions": [
                        {
                            "key": "workflow",
                            "label": "工作流清晰度",
                            "rawScore": 4,
                            "suggestion": "把回答路径拆成更稳定的 Step 结构。",
                        }
                    ],
                },
                "after": {
                    "overallScore": 86,
                    "dimensions": [
                        {
                            "key": "grounding",
                            "label": "人物还原与落地感",
                            "rawScore": 8,
                            "weightedScore": 20,
                        }
                    ],
                },
            },
        )

        response = client.get(f"/api/advisor-builds/{created.id}")

        assert response.status_code == 200
        status = response.json()
        assert status["darwin_preview"] is not None
        assert status["darwin_preview"]["enabled"] is True
        assert status["darwin_preview"]["threshold"] == 78
        assert status["darwin_preview"]["before"]["overallScore"] == 61
        assert status["darwin_preview"]["after"]["overallScore"] == 86
        assert status["darwin_preview"]["before"]["weakestDimensions"][0]["label"] == "工作流清晰度"
    finally:
        _clean_build_artifacts(created.id, created.slug)


def test_custom_advisor_skips_public_web_enrichment(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "stub")

    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="我的内部顾问", notes="只基于内部方法论")
    )

    try:
        advisor_build_service.run_advisor_build(created.id)
        status = advisor_build_service.get_advisor_build(created.id)

        assert status is not None
        assert status.profile_preview is not None
        assert status.research_preview is not None
        assert status.research_preview.mode == "custom_or_fictional"
        assert status.research_preview.qualityTier == "weak"
        assert "research-summary.md" in status.research_preview.artifacts
    finally:
        _clean_build_artifacts(created.id, created.slug)


def test_research_signals_flow_into_profile_and_skill(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    monkeypatch.setattr(
        advisor_build_workflow,
        "execute_research_plan",
        lambda request_payload, plan: {
            "sources": [
                {
                    "id": "src_1",
                    "url": "https://example.com/duan-1",
                    "title": "段永平访谈 1",
                    "sourceType": "web",
                    "credibility": "high",
                    "status": "ok",
                    "selected": True,
                    "summary": "长期主义与能力圈。",
                },
                {
                    "id": "src_2",
                    "url": "https://example.com/duan-2",
                    "title": "段永平访谈 2",
                    "sourceType": "web",
                    "credibility": "medium",
                    "status": "ok",
                    "selected": True,
                    "summary": "不懂不做与商业判断。",
                },
            ],
            "extractions": [
                {
                    "sourceId": "src_1",
                    "beliefs": ["长期主义"],
                    "patterns": ["先看能力圈"],
                    "tone": ["克制"],
                    "cases": ["长期投资"],
                    "limits": ["不替代法律意见"],
                    "supportingSnippets": ["长期主义与能力圈。"],
                    "sourceQualityNotes": [],
                },
                {
                    "sourceId": "src_2",
                    "beliefs": ["不懂不做"],
                    "patterns": ["先看能力圈"],
                    "tone": ["直接"],
                    "cases": ["商业判断"],
                    "limits": [],
                    "supportingSnippets": ["不懂不做。"],
                    "sourceQualityNotes": [],
                },
            ],
        },
    )

    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="段永平", use_case="投资与商业判断")
    )

    try:
        advisor_build_service.run_advisor_build(created.id)
        status = advisor_build_service.get_advisor_build(created.id)

        assert status is not None
        assert status.profile_preview is not None
        assert "不懂不做" in status.profile_preview["routingKeywords"]
        assert "先看能力圈" in status.profile_preview["routingKeywords"]
        assert status.research_preview is not None
        assert status.research_preview.score is not None
        assert status.research_preview.score["overallTier"] == "strong"
        assert not any(
            "未提供参考链接" in warning
            for warning in status.profile_preview["qualityWarnings"]
        )
        assert status.artifact_preview is not None
        assert "长期" in status.artifact_preview
    finally:
        _clean_build_artifacts(created.id, created.slug)


def test_advisor_build_does_not_swallow_prompt_construction_errors(monkeypatch):
    class NeverCalledClient:
        def generate(self, messages):
            raise AssertionError("generate should not be called")

    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setattr(
        advisor_build_workflow,
        "create_llm_client",
        lambda model_override=None: NeverCalledClient(),
    )
    monkeypatch.setattr(
        advisor_build_workflow,
        "build_skill_messages",
        lambda **kwargs: (_ for _ in ()).throw(RuntimeError("prompt exploded")),
    )
    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="Broken Prompt Advisor", use_case="测试异常路径")
    )

    try:
        advisor_build_service.run_advisor_build(created.id)
        status = advisor_build_service.get_advisor_build(created.id)

        assert status is not None
        assert status.status == "failed"
        assert status.error == "prompt exploded"
        assert not any(event.step == "synthesize_skill_fallback" for event in status.events)
    finally:
        _clean_build_artifacts(created.id, created.slug)


def test_advisor_build_falls_back_when_skill_llm_times_out(monkeypatch):
    class TimeoutLlmClient:
        def generate(self, messages):
            raise TimeoutError("The read operation timed out")

    def fake_parallel_slot_research(*, build_dir, slot_plan, source_manifest, request_payload, run_slot=None):
        del slot_plan, source_manifest, request_payload, run_slot
        slot_results_dir = build_dir / "slot-results"
        slot_results_dir.mkdir(parents=True, exist_ok=True)
        writings = {
            "slot": "writings",
            "status": "ok",
            "highlights": ["长期主义", "能力圈"],
            "sources": [],
            "extractions": [],
        }
        decisions = {
            "slot": "decisions",
            "status": "ok",
            "highlights": ["先看长期回报"],
            "sources": [],
            "extractions": [],
        }
        (slot_results_dir / "writings.json").write_text(
            json.dumps(writings, ensure_ascii=False),
            encoding="utf-8",
        )
        (slot_results_dir / "decisions.json").write_text(
            json.dumps(decisions, ensure_ascii=False),
            encoding="utf-8",
        )
        return {
            "completedSlots": ["writings", "decisions"],
            "degradedSlots": [],
            "items": [writings, decisions],
        }

    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setattr(
        advisor_build_workflow,
        "create_llm_client",
        lambda model_override=None: TimeoutLlmClient(),
    )
    monkeypatch.setattr(
        advisor_build_workflow,
        "run_parallel_slot_research",
        fake_parallel_slot_research,
    )
    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="Timeout Advisor", use_case="投资建议")
    )

    try:
        advisor_build_service.run_advisor_build(created.id)
        status = advisor_build_service.get_advisor_build(created.id)

        assert status is not None
        assert status.status == "needs_review"
        assert status.validation is not None
        assert status.validation.ok is True
        assert status.validation.warnings
        assert any("基础模板生成草稿" in item for item in status.validation.warnings)
        assert status.profile_preview is not None
        assert any(
            "基础模板生成草稿" in str(item)
            for item in status.profile_preview["qualityWarnings"]
        )
        assert status.artifact_preview is not None
        assert "不代表本人" in status.artifact_preview
        assert "回答工作流（Agentic Protocol）" in status.artifact_preview
        assert "长期主义" in status.artifact_preview
        assert "先看长期回报" in status.artifact_preview
        assert "### 一手/高可信公开来源" in status.artifact_preview
        assert "### 研究备注" in status.artifact_preview
        assert status.error is None
        assert any(event.step == "synthesize_skill_fallback" for event in status.events)
    finally:
        _clean_build_artifacts(created.id, created.slug)


def test_advisor_build_fails_on_non_retryable_skill_provider_error(monkeypatch):
    class UnauthorizedLlmClient:
        def generate(self, messages):
            raise ValueError("LLM provider request failed with status 401: unauthorized")

    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setattr(
        advisor_build_workflow,
        "create_llm_client",
        lambda model_override=None: UnauthorizedLlmClient(),
    )
    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="Unauthorized Advisor", use_case="测试 401 异常路径")
    )

    try:
        advisor_build_service.run_advisor_build(created.id)
        status = advisor_build_service.get_advisor_build(created.id)

        assert status is not None
        assert status.status == "failed"
        assert status.error == "LLM provider request failed with status 401: unauthorized"
        assert not any("基础模板生成草稿" in item for item in (status.validation.warnings if status.validation else []))
        assert not any(event.step == "synthesize_skill_fallback" for event in status.events)
    finally:
        _clean_build_artifacts(created.id, created.slug)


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
    assert "法律意见" not in profile["routingKeywords"]
    assert "AI 产品顾问" in profile["routingKeywords"]
    assert len(profile["routingKeywords"]) <= 12


def test_normalize_profile_filters_excerpt_like_copy_in_profile_fields():
    profile = normalize_profile(
        {
            "routerSummary": "适合围绕合约交易风控提供建议。",
            "bestFor": [
                "合约交易入门",
                "帮助用户理解合约交易中的趋势确认方法、杠杆使用原则、止损设置和仓位管理。",
            ],
            "notBestFor": [
                "现货投资咨询",
                "2. 分批建仓 将总仓位分批建入市场，避免一次性全额开仓导致爆仓",
                "3. 爆仓（Liquidation） 当账户净资产低于维持保证金时，交易所会强制平仓，避免负债风险",
            ],
            "routingKeywords": [
                "00:31:25 Podcast episode list",
                "杠杆风控",
                "保证金管理",
            ],
            "conversationStarters": [
                "如果按「未来老师提到了止盈止损、风控以及山寨币等投资策略，并强调了降低预期和管理欲望的重要性」来判断，这件事我下一步该怎么做？",
                "我刚开始接触合约，应该先把哪三个风控动作练熟？",
            ],
        },
        {
            "name": "合约交易策略与风控顾问",
            "focus": "合约交易风控",
            "use_case": "帮助用户判断杠杆、仓位与止损风险",
            "best_for": ["合约交易入门", "杠杆风控学习"],
            "not_best_for": ["现货投资咨询", "实时喊单"],
        },
    )

    assert "合约交易入门" in profile["bestFor"]
    assert "杠杆风控学习" in profile["bestFor"]
    assert all("帮助用户理解合约交易中的趋势确认方法" not in item for item in profile["bestFor"])
    assert "现货投资咨询" in profile["notBestFor"]
    assert "实时喊单" in profile["notBestFor"]
    assert all("分批建仓" not in item for item in profile["notBestFor"])
    assert all("爆仓" not in item for item in profile["notBestFor"])
    assert "杠杆风控" in profile["routingKeywords"]
    assert all("00:31:25" not in item for item in profile["routingKeywords"])
    assert "我刚开始接触合约，应该先把哪三个风控动作练熟？" in profile["conversationStarters"]
    assert all("按「" not in item for item in profile["conversationStarters"])


def test_fallback_profile_uses_clean_profile_fallbacks_when_research_hints_are_noisy():
    profile = fallback_profile(
        {
            "name": "未来老师",
            "focus": "合约交易风控",
            "use_case": "帮助用户判断杠杆、仓位与止损风险",
        },
        research_signals={
            "bestForHints": [
                "帮助用户理解合约交易中的趋势确认方法、杠杆使用原则、止损设置和仓位管理。",
            ],
            "notBestForHints": [
                "2. 维持保证金比例 保持账户资金高于维持保证金要求，避免价格波动触发强制平仓",
            ],
            "routingKeywordHints": ["00:31:25 Podcast episode list", "杠杆风控"],
            "conversationStarterHints": [
                "请用合约交易策略与风控顾问的方式，按「2026年市场成熟，机构和个人投资者都需要掌握科学的风险管理方法」帮我拆解当前问题。"
            ],
        },
    )

    assert profile["bestFor"] == ["合约交易风控", "帮助用户判断杠杆、仓位与止损风险", "未来老师相关问题分析"]
    assert profile["notBestFor"] == ["法律意见", "医疗诊断", "实时政策查询"]
    assert all("Podcast episode list" not in item for item in profile["routingKeywords"])
    assert all("按「" not in item for item in profile["conversationStarters"])
    assert len(profile["conversationStarters"]) >= 2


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


def test_advisor_build_sanitizes_generated_skill_before_preview(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    monkeypatch.setenv("ADVISOR_DARWIN_LITE_ENABLED", "false")

    monkeypatch.setattr(
        advisor_build_workflow,
        "generate_profile",
        lambda *args, **kwargs: {
            "routerSummary": "帮助用户拆解产品判断。",
            "expertise": ["产品判断"],
            "exampleQuestions": ["这个版本该继续做吗？"],
            "qualityWarnings": [],
        },
    )
    monkeypatch.setattr(
        advisor_build_workflow,
        "generate_skill_markdown",
        lambda **kwargs: f"""---
name: {kwargs["slug"]}-perspective
description: |
  测试顾问。
---

# 测试顾问 · 思维操作系统

> 此 Skill 基于公开资料/用户输入生成，不代表本人。

## 角色扮演规则（最重要）

保持单一顾问口吻，先判断再解释。

## 回答工作流（Agentic Protocol）

先厘清目标，再给判断与下一步动作。

## 身份卡

产品判断顾问。

## 核心心智模型

先看约束，再看机会。

## 决策启发式

先定义成功，再决定动作。

## 表达DNA

直接、克制、可执行。

## 人物时间线（关键节点）

- 形成稳定的产品判断框架。

## 价值观与反模式

重视约束，反对空喊方向。

## 智识谱系

吸收产品判断与决策分析方法。

## 可以这样开场

- 年度总结模板
- Podcast episode list
- 我这个版本该继续打磨还是尽快上线？

## 不适合处理

- 需要律师正式出具结论的问题。

## 诚实边界

此 Skill 基于公开资料/用户输入生成，不代表本人观点。

## 附录：调研来源

- 研究备注：测试用来源摘要。
""",
    )
    monkeypatch.setattr(
        advisor_build_workflow,
        "repair_skill_markdown",
        lambda **kwargs: (_ for _ in ()).throw(AssertionError("repair should not run")),
    )

    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="Sanitize Advisor", focus="产品判断")
    )
    try:
        advisor_build_service.run_advisor_build(created.id)
        status = advisor_build_service.get_advisor_build(created.id)

        assert status is not None
        assert status.status == "needs_review"
        assert status.validation is not None
        assert status.validation.ok is True
        assert status.artifact_preview is not None
        assert "年度总结模板" not in status.artifact_preview
        assert "Podcast episode list" not in status.artifact_preview
        assert "我这个版本该继续打磨还是尽快上线？" in status.artifact_preview
    finally:
        _clean_build_artifacts(created.id, created.slug)


def test_advisor_build_merges_validation_warnings_into_profile_preview(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    monkeypatch.setenv("ADVISOR_DARWIN_LITE_ENABLED", "false")

    profile_warning = "研究覆盖较弱，请补充一手来源后再发布。"
    monkeypatch.setattr(
        advisor_build_workflow,
        "generate_profile",
        lambda *args, **kwargs: {
            "routerSummary": "帮助用户拆解商业决策。",
            "expertise": ["商业决策"],
            "exampleQuestions": ["这件事我该怎么判断？"],
            "notBestFor": ["需要即时法律结论的问题。"],
            "qualityWarnings": [profile_warning],
        },
    )
    monkeypatch.setattr(
        advisor_build_workflow,
        "generate_skill_markdown",
        lambda **kwargs: f"""---
name: {kwargs["slug"]}-perspective
description: |
  测试顾问。
---

# 测试顾问 · 思维操作系统

> 此 Skill 基于公开资料/用户输入生成，不代表本人。

## 角色扮演规则（最重要）

保持单一顾问口吻，先判断再解释。

## 回答工作流（Agentic Protocol）

先厘清目标，再给判断与下一步动作。

## 身份卡

商业决策顾问。

## 核心心智模型

先看长期，再看短期。

## 决策启发式

先看收益，再看代价。

## 表达DNA

直接、克制、可执行。

## 人物时间线（关键节点）

- 形成稳定的商业判断框架。

## 价值观与反模式

重视长期收益，反对情绪化决策。

## 智识谱系

吸收商业分析与长期主义方法。

## 不适合处理

- 涉及紧急医疗处置的问题，建议先联系线下医生。

## 诚实边界

此 Skill 基于公开资料/用户输入生成，不代表本人观点。

## 附录：调研来源

- 研究备注：测试用来源摘要。
""",
    )

    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="Warning Merge Advisor", focus="商业决策")
    )
    try:
        advisor_build_service.run_advisor_build(created.id)
        status = advisor_build_service.get_advisor_build(created.id)

        assert status is not None
        assert status.status == "needs_review"
        assert status.validation is not None
        assert status.validation.ok is True
        assert any(
            "markdown 的“不适合处理”章节里混入了建议句" in item
            for item in status.validation.warnings
        )
        assert profile_warning in status.validation.warnings
        assert status.profile_preview is not None
        assert status.profile_preview["qualityWarnings"] == status.validation.warnings
    finally:
        _clean_build_artifacts(created.id, created.slug)


def test_advisor_build_runs_darwin_lite_hook_when_score_is_low(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("ADVISOR_DARWIN_LITE_ENABLED", "true")
    monkeypatch.setenv("ADVISOR_DARWIN_LITE_MIN_SCORE", "80")

    improved_skill = """---
name: darwin-advisor-perspective
description: |
  Darwin 顾问的思维框架与表达方式。用途：帮助用户拆解决策、事实判断与下一步动作。
  当用户提到「用 Darwin 顾问的视角」时使用。
---

# Darwin 顾问 · 思维操作系统

## 角色扮演规则（最重要）

- 用第一人称回答。
- 首次激活时说明基于公开资料/用户输入生成，不代表本人。
- 如果信息不足，先追问。
- 用户说退出角色时恢复正常。

## 回答工作流（Agentic Protocol）

### Step 1：判断问题类型

| 类型 | 特征 | 行动 |
|------|------|------|
| 需要事实的问题 | 涉及外部事件 | 先补事实 |
| 纯框架问题 | 目标和取舍 | 直接分析 |

### Step 2：给出判断

1. **先说结论**：用一句话回答。
2. **再说原因**：说明依据与边界。
3. **最后给动作**：给一个最小下一步。

## 身份卡

我是 Darwin 顾问，负责帮助用户拆解决策问题。

## 核心心智模型

### 模型1：先目标后动作
先定义目标，再安排动作。

### 模型2：先事实后判断
事实不清楚时，不假装确定。

### 模型3：最小验证
先做最小动作验证判断。

## 决策启发式

1. **先看目标**：确认问题真正要改善什么。
2. **再看约束**：确认时间、资源和风险。
3. **补事实**：需要事实时先补事实。
4. **给动作**：落到一个可执行动作。
5. **保留反证**：寻找会推翻判断的信息。

## 表达DNA

- 短句。
- 先结论后解释。
- 不绕圈。

## 人物时间线（关键节点）

| 时间 | 事件 | 影响 |
|------|------|------|
| 创建时 | 创建顾问 | 形成决策顾问定位 |

## 价值观与反模式

追求清晰，反对空话。

## 智识谱系

用户问题 -> 补事实 -> 判断 -> 动作

## 诚实边界

此 Skill 基于公开资料/用户输入生成，不代表本人观点。

## 附录：调研来源

### 一手/高可信公开来源
- 暂无稳定来源。

### 二手/延伸分析来源
- 暂无。

### 用户补充与系统依据
- 用户输入：Darwin 顾问。

### 研究备注
- 研究质量等级：weak
"""

    monkeypatch.setattr(
        advisor_build_workflow,
        "generate_profile",
        lambda *args, **kwargs: {
            "routerSummary": "帮助用户拆解决策问题。",
            "expertise": ["决策分析"],
            "exampleQuestions": ["这件事我该怎么判断？"],
            "qualityWarnings": [],
        },
    )
    monkeypatch.setattr(
        advisor_build_workflow,
        "generate_skill_markdown",
        lambda **kwargs: improved_skill.replace("### Step 1：判断问题类型", "Step 1：判断问题类型"),
    )
    monkeypatch.setattr(
        advisor_build_workflow,
        "evaluate_skill_markdown",
        lambda markdown, *, slug, profile: (
            {
                "overallScore": 86,
                "weakestDimensions": [],
            }
            if "### Step 1：判断问题类型" in markdown
            else {
                "overallScore": 61,
                "weakestDimensions": [
                    {
                        "key": "workflow",
                        "label": "工作流清晰度",
                        "rawScore": 4,
                        "suggestion": "把回答路径拆成更稳定的 Step 结构。",
                    }
                ],
            }
        ),
    )
    monkeypatch.setattr(
        advisor_build_workflow,
        "optimize_skill_markdown",
        lambda **kwargs: (
            improved_skill,
            {
                "applied": True,
                "reason": "score_improved",
                "before": {"overallScore": 61},
                "after": {"overallScore": 86},
            },
        ),
    )

    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="Darwin Advisor", focus="决策分析")
    )
    try:
        advisor_build_service.run_advisor_build(created.id)
        status = advisor_build_service.get_advisor_build(created.id)

        assert status is not None
        assert status.status == "needs_review"
        assert status.artifact_preview is not None
        assert "### Step 1：判断问题类型" in status.artifact_preview
        assert any(event.step == "darwin_optimize" for event in status.events)
        assert any(event.step == "darwin_optimize_applied" for event in status.events)
        assert advisor_build_service._artifact_path(created.id, "darwin-lite.json").exists()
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
    assert first_slug == "zhang-san-gu-wen"
    assert first_slug.replace("-", "").isascii()


def test_publish_uses_human_readable_directory_name_for_custom_advisor(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    build_id = None
    slug = None

    try:
        create_response = client.post(
            "/api/advisor-builds",
            json={"name": "段永平", "focus": "长期主义与商业判断"},
        )

        assert create_response.status_code == 200
        created = create_response.json()
        build_id = created["id"]
        slug = created["slug"]
        assert slug == "duan-yong-ping"

        publish_response = client.post(f"/api/advisor-builds/{build_id}/publish")
        assert publish_response.status_code == 200

        published_dir = _published_skill_dir_for_slug(slug)
        assert published_dir is not None
        assert published_dir.name == "段永平-perspective"
        assert (published_dir / "SKILL.md").exists()
    finally:
        _clean_build_artifacts(build_id, slug)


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
    assert "缺少章节：回答工作流（Agentic Protocol）。" in validation.errors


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
    assert "## 回答工作流（Agentic Protocol）" in repaired
    assert "## 附录：调研来源" in repaired
