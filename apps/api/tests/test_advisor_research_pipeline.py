from app.advisor_builds import service as advisor_build_service
from app.advisor_builds.research_executor import (
    _build_searxng_search_url,
    execute_research_plan,
    search_web,
)
from app.advisor_builds.research import (
    classify_advisor_request,
    extract_advisor_subject,
    normalize_research_mode,
)
from app.advisor_builds.research_planner import build_research_plan
from app.advisor_builds.research_synthesizer import synthesize_research_assets
from app.advisor_builds.workflow import AdvisorBuildWorkflow, create_advisor_build_steps
from app.agent_runtime.artifacts import ArtifactStore, utc_now
from app.agent_runtime.schemas import RuntimeContext, RuntimeJob


def test_get_advisor_build_reads_research_plan_and_score_artifacts(tmp_path, monkeypatch):
    store = ArtifactStore(tmp_path / "runtime")
    monkeypatch.setattr(advisor_build_service, "_STORE", store)

    build_id = "ab_test_research_contract"
    store.create_build_dirs(build_id)
    store.write_job(
        RuntimeJob(
            id=build_id,
            status="needs_review",
            name="Test Advisor",
            slug="test-advisor",
            current_step="ready_for_review",
            error=None,
            request={},
            created_at=utc_now(),
            updated_at=utc_now(),
        )
    )
    store.write_artifact_json(
        build_id,
        "research-signals.json",
        {
            "mode": "public_figure",
            "qualityTier": "strong",
            "sourceCount": 3,
        },
    )
    store.write_artifact_json(
        build_id,
        "research-plan.json",
        {
            "advisorType": "public_figure",
            "slots": ["identity", "beliefs", "tone"],
            "publicWebEnabled": True,
        },
    )
    store.write_artifact_json(
        build_id,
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

    status = advisor_build_service.get_advisor_build(build_id)

    assert status is not None
    assert status.research_preview is not None
    assert status.research_preview.mode == "public_figure"
    assert status.research_preview.qualityTier == "strong"
    assert status.research_preview.sourceCount == 3
    assert status.research_preview.plan["advisorType"] == "public_figure"
    assert status.research_preview.score["overallTier"] == "strong"
    assert "research-plan.json" in status.research_preview.artifacts
    assert "research-score.json" in status.research_preview.artifacts


def test_get_advisor_build_keeps_existing_research_preview_fields_without_new_artifacts(
    tmp_path, monkeypatch
):
    store = ArtifactStore(tmp_path / "runtime")
    monkeypatch.setattr(advisor_build_service, "_STORE", store)

    build_id = "ab_test_research_compat"
    store.create_build_dirs(build_id)
    store.write_job(
        RuntimeJob(
            id=build_id,
            status="needs_review",
            name="Compatibility Advisor",
            slug="compatibility-advisor",
            current_step="ready_for_review",
            error=None,
            request={},
            created_at=utc_now(),
            updated_at=utc_now(),
        )
    )
    store.write_artifact_json(
        build_id,
        "research-signals.json",
        {
            "mode": "custom_or_fictional",
            "qualityTier": "weak",
            "sourceCount": 0,
        },
    )

    status = advisor_build_service.get_advisor_build(build_id)

    assert status is not None
    assert status.research_preview is not None
    assert status.research_preview.mode == "custom_or_fictional"
    assert status.research_preview.qualityTier == "weak"
    assert status.research_preview.sourceCount == 0
    assert status.research_preview.plan is None
    assert status.research_preview.score is None


def test_get_advisor_build_degrades_when_research_score_json_is_corrupt(tmp_path, monkeypatch):
    store = ArtifactStore(tmp_path / "runtime")
    monkeypatch.setattr(advisor_build_service, "_STORE", store)

    build_id = "ab_test_research_corrupt_score"
    store.create_build_dirs(build_id)
    store.write_job(
        RuntimeJob(
            id=build_id,
            status="needs_review",
            name="Corrupt Score Advisor",
            slug="corrupt-score-advisor",
            current_step="ready_for_review",
            error=None,
            request={},
            created_at=utc_now(),
            updated_at=utc_now(),
        )
    )
    store.write_artifact_json(
        build_id,
        "research-signals.json",
        {
            "mode": "public_figure",
            "qualityTier": "medium",
            "sourceCount": 1,
        },
    )
    store.artifact_path(build_id, "research-score.json").write_text("{", encoding="utf-8")

    status = advisor_build_service.get_advisor_build(build_id)

    assert status is not None
    assert status.research_preview is not None
    assert status.research_preview.mode == "public_figure"
    assert status.research_preview.score is None


def test_get_advisor_build_degrades_when_research_signals_json_is_corrupt(tmp_path, monkeypatch):
    store = ArtifactStore(tmp_path / "runtime")
    monkeypatch.setattr(advisor_build_service, "_STORE", store)

    build_id = "ab_test_research_corrupt_signals"
    store.create_build_dirs(build_id)
    store.write_job(
        RuntimeJob(
            id=build_id,
            status="needs_review",
            name="Corrupt Signals Advisor",
            slug="corrupt-signals-advisor",
            current_step="ready_for_review",
            error=None,
            request={},
            created_at=utc_now(),
            updated_at=utc_now(),
        )
    )
    store.artifact_path(build_id, "research-signals.json").write_text("{", encoding="utf-8")
    store.write_artifact_json(
        build_id,
        "research-score.json",
        {
            "overallTier": "weak",
            "coverageScore": 0.2,
            "sourceQualityScore": 0.1,
            "consistencyScore": 0.3,
            "specificityScore": 0.2,
            "hallucinationRisk": 0.8,
            "warnings": ["缺少可靠来源，仅能生成基础研究草稿。"],
        },
    )

    status = advisor_build_service.get_advisor_build(build_id)

    assert status is not None
    assert status.research_preview is None


def test_get_advisor_build_downgrades_invalid_research_quality_tier(
    tmp_path, monkeypatch
):
    store = ArtifactStore(tmp_path / "runtime")
    monkeypatch.setattr(advisor_build_service, "_STORE", store)

    build_id = "ab_test_research_dirty_tier"
    store.create_build_dirs(build_id)
    store.write_job(
        RuntimeJob(
            id=build_id,
            status="needs_review",
            name="Dirty Tier Advisor",
            slug="dirty-tier-advisor",
            current_step="ready_for_review",
            error=None,
            request={},
            created_at=utc_now(),
            updated_at=utc_now(),
        )
    )
    store.write_artifact_json(
        build_id,
        "research-signals.json",
        {
            "mode": "public_figure",
            "qualityTier": "low",
            "sourceCount": 1,
        },
    )

    status = advisor_build_service.get_advisor_build(build_id)

    assert status is not None
    assert status.research_preview is not None
    assert status.research_preview.mode == "public_figure"
    assert status.research_preview.qualityTier == "weak"
    assert status.research_preview.sourceCount == 1


def test_public_figure_plan_enables_public_web_and_identity_slots():
    plan = build_research_plan(
        {
            "name": "段永平",
            "focus": "",
            "use_case": "投资与商业判断",
            "notes": "",
        }
    )

    assert plan["advisorType"] == "public_figure"
    assert plan["publicWebEnabled"] is True
    assert "identity" in plan["slots"]
    assert "signature_beliefs" in plan["slots"]


def test_english_public_figure_with_descriptor_enables_public_web():
    payload = {
        "name": "Jeff Cavaliere(油管健身博主）",
        "focus": "",
        "use_case": "健身训练建议",
        "notes": "",
    }

    assert classify_advisor_request(payload) == "public_figure"

    plan = build_research_plan(payload)
    assert plan["advisorType"] == "public_figure"
    assert plan["publicWebEnabled"] is True


def test_extract_advisor_subject_keeps_display_but_normalizes_search_name():
    subject = extract_advisor_subject("Jeff Cavaliere(油管健身博主）")

    assert subject.raw_name == "Jeff Cavaliere(油管健身博主）"
    assert subject.canonical_name == "Jeff Cavaliere"
    assert subject.descriptors == ["油管健身博主"]


def test_extract_advisor_subject_strips_trailing_role_suffix_for_public_figure_inputs():
    subject = extract_advisor_subject("段永平顾问")

    assert subject.canonical_name == "段永平"
    assert classify_advisor_request({"name": "段永平顾问"}) == "public_figure"


def test_generic_advisor_direction_is_not_misclassified_as_public_figure():
    payload = {
        "name": "虚拟货币投资复盘顾问",
        "focus": "投资判断与风险复盘",
        "use_case": "帮助用户复盘虚拟货币投资选择、识别项目假设和风险",
        "notes": "强调赔率、假设验证、监管风险和认知偏差。",
    }

    assert classify_advisor_request(payload) == "known_topic_or_brand"


def test_custom_advisor_plan_disables_public_web_by_default():
    plan = build_research_plan(
        {
            "name": "我的内部策略顾问",
            "notes": "只基于团队方法论",
        }
    )

    assert plan["advisorType"] == "custom_or_fictional"
    assert plan["publicWebEnabled"] is False


def test_workflow_research_plan_step_persists_research_plan_artifact(tmp_path):
    store = ArtifactStore(tmp_path / "runtime")
    build_id = "ab_test_research_plan"
    store.create_build_dirs(build_id)
    job = RuntimeJob(
        id=build_id,
        status="running",
        name="段永平",
        slug="duan-yongping",
        current_step="advisor_classify",
        error=None,
        request={"name": "段永平", "use_case": "投资与商业判断"},
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    store.write_job(job)
    workflow = AdvisorBuildWorkflow(
        store=store,
        template_path=tmp_path / "template.md",
        extraction_framework_path=tmp_path / "framework.md",
        max_source_chars=2048,
    )

    workflow.research_plan(RuntimeContext(build_id=build_id, job=job))

    persisted_plan = store.read_artifact_json(build_id, "research-plan.json")
    steps = [
        step.name
        for step in create_advisor_build_steps(
            store=store,
            template_path=tmp_path / "template.md",
            extraction_framework_path=tmp_path / "framework.md",
        )
    ]
    events = store.read_events(build_id)

    assert persisted_plan is not None
    assert persisted_plan["advisorType"] == "public_figure"
    assert persisted_plan["publicWebEnabled"] is True
    assert steps[1:8] == [
        "source_ingest",
        "advisor_classify",
        "research_plan",
        "parallel_research",
        "research_summarize",
        "distill",
        "profile_generate",
    ]
    assert any(
        event.step == "research_plan" and "public_figure" in event.message
        for event in events
    )


def test_topic_advisor_plan_bridges_from_known_topic_mode():
    plan = build_research_plan(
        {
            "name": "Growth Framework Advisor",
            "focus": "增长框架",
            "use_case": "帮助用户梳理方法",
            "notes": "",
        }
    )

    assert plan["advisorType"] == "topic_advisor"
    assert plan["publicWebEnabled"] is True
    assert "frameworks" in plan["slots"]
    assert normalize_research_mode(plan["advisorType"]) == "known_topic_or_brand"


def test_executor_returns_structured_extractions_for_public_figure(monkeypatch):
    monkeypatch.setattr(
        "app.advisor_builds.research_executor.search_web",
        lambda query, max_results=5: [
            {"url": "https://example.com/duan", "title": "段永平访谈"},
        ],
    )
    monkeypatch.setattr(
        "app.advisor_builds.research_executor.fetch_page_text",
        lambda url, max_chars=12000: "段永平强调长期主义，不懂不做，重视商业本质，判断时先看能力圈。",
    )

    result = execute_research_plan(
        {"name": "段永平", "use_case": "商业判断"},
        {
            "advisorType": "public_figure",
            "slots": ["identity", "signature_beliefs", "tone"],
            "publicWebEnabled": True,
            "retrievalBudget": {"maxSources": 3, "maxFetchChars": 12000},
        },
    )

    assert len(result["sources"]) == 1
    assert result["sources"][0]["sourceType"] == "web"
    assert result["sources"][0]["status"] == "ok"
    assert "长期主义" in result["extractions"][0]["beliefs"]
    assert result["extractions"][0]["tone"]


def test_executor_public_figure_query_includes_normalized_name_and_descriptor(monkeypatch):
    captured_queries: list[str] = []
    monkeypatch.setattr(
        "app.advisor_builds.research_executor.search_web",
        lambda query, max_results=5: (
            captured_queries.append(query)
            or [{"url": "https://example.com/jeff", "title": "Jeff Cavaliere interview"}]
        ),
    )
    monkeypatch.setattr(
        "app.advisor_builds.research_executor.fetch_page_text",
        lambda url, max_chars=12000: "Jeff Cavaliere discusses training principles and exercise form.",
    )

    execute_research_plan(
        {"name": "Jeff Cavaliere(油管健身博主）", "use_case": "健身训练建议"},
        {
            "advisorType": "public_figure",
            "slots": ["identity", "signature_beliefs", "tone"],
            "publicWebEnabled": True,
            "retrievalBudget": {"maxSources": 3, "maxFetchChars": 12000},
        },
    )

    assert captured_queries
    assert "Jeff Cavaliere" in captured_queries[0]
    assert "油管健身博主" in captured_queries[0]
    assert "访谈 观点 方法论" in captured_queries[0]


def test_executor_filters_low_signal_podcast_sources_and_timestamp_noise(monkeypatch):
    monkeypatch.setattr(
        "app.advisor_builds.research_executor.search_web",
        lambda query, max_results=5: [
            {
                "url": "https://podcasts.apple.com/us/podcast/random-show/id123",
                "title": "Random Show - Apple Podcasts",
                "summary": "Episodes Random Show",
                "searchProvider": "tavily",
            },
            {
                "url": "https://example.com/jeff-interview",
                "title": "Jeff Cavaliere interview",
                "summary": "Jeff Cavaliere shares training principles.",
                "searchProvider": "duckduckgo",
            },
        ],
    )
    monkeypatch.setattr(
        "app.advisor_builds.research_executor.fetch_page_text",
        lambda url, max_chars=12000: (
            "31:25 Jeff Cavaliere 相关内容 图表来源。"
            "Jeff Cavaliere 强调训练时先保证动作标准，再逐步提高负荷。"
            if "jeff-interview" in url
            else "Episodes Random Show"
        ),
    )

    result = execute_research_plan(
        {"name": "Jeff Cavaliere(油管健身博主）", "use_case": "健身训练建议"},
        {
            "advisorType": "public_figure",
            "slots": ["identity", "signature_beliefs", "tone"],
            "publicWebEnabled": True,
            "retrievalBudget": {"maxSources": 5, "maxFetchChars": 12000},
        },
    )

    assert len(result["sources"]) == 1
    assert result["sources"][0]["url"] == "https://example.com/jeff-interview"
    assert result["sources"][0]["status"] == "ok"
    joined_beliefs = " ".join(result["extractions"][0]["beliefs"])
    joined_patterns = " ".join(result["extractions"][0]["patterns"])
    assert "31:25" not in joined_beliefs
    assert "图表来源" not in joined_beliefs
    assert "31:25" not in joined_patterns


def test_search_web_merges_tavily_and_duckduckgo_results(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    monkeypatch.setattr(
        "app.advisor_builds.research_executor._search_web_with_tavily",
        lambda query, max_results=5: [
            {
                "url": "https://example.com/tavily",
                "title": "Tavily Result",
                "summary": "来自 tavily",
                "rawContent": "来自 tavily 的正文",
                "searchProvider": "tavily",
            }
        ],
    )
    monkeypatch.setattr(
        "app.advisor_builds.research_executor._search_web_with_duckduckgo",
        lambda query, max_results=5: [
            {
                "url": "https://example.com/ddg",
                "title": "DuckDuckGo Result",
                "searchProvider": "duckduckgo",
            }
        ],
    )
    monkeypatch.setattr(
        "app.advisor_builds.research_executor._search_web_with_searxng",
        lambda query, max_results=5: [],
    )

    results = search_web("段永平 访谈 观点")

    assert len(results) == 2
    assert results[0]["searchProvider"] == "tavily"
    assert results[1]["searchProvider"] == "duckduckgo"


def test_search_web_falls_back_to_duckduckgo_when_tavily_has_no_results(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    monkeypatch.setattr(
        "app.advisor_builds.research_executor._search_web_with_tavily",
        lambda query, max_results=5: [],
    )
    monkeypatch.setattr(
        "app.advisor_builds.research_executor._search_web_with_duckduckgo",
        lambda query, max_results=5: [
            {
                "url": "https://example.com/ddg",
                "title": "DuckDuckGo Result",
                "searchProvider": "duckduckgo",
            }
        ],
    )
    monkeypatch.setattr(
        "app.advisor_builds.research_executor._search_web_with_searxng",
        lambda query, max_results=5: [],
    )

    results = search_web("段永平 访谈 观点")

    assert len(results) == 1
    assert results[0]["searchProvider"] == "duckduckgo"


def test_search_web_includes_optional_searxng_results(monkeypatch):
    monkeypatch.setenv("TAVILY_API_KEY", "test-key")
    monkeypatch.setenv("SEARXNG_BASE_URL", "https://searx.example.com")
    monkeypatch.setattr(
        "app.advisor_builds.research_executor._search_web_with_tavily",
        lambda query, max_results=5: [],
    )
    monkeypatch.setattr(
        "app.advisor_builds.research_executor._search_web_with_duckduckgo",
        lambda query, max_results=5: [],
    )
    monkeypatch.setattr(
        "app.advisor_builds.research_executor._search_web_with_searxng",
        lambda query, max_results=5: [
            {
                "url": "https://example.com/searxng",
                "title": "SearXNG Result",
                "searchProvider": "searxng",
            }
        ],
    )

    results = search_web("Jeff Cavaliere 健身训练")

    assert len(results) == 1
    assert results[0]["searchProvider"] == "searxng"


def test_build_searxng_search_url_accepts_base_url_without_search_path():
    url = _build_searxng_search_url("http://45.152.66.126:8888", "Jeff Cavaliere")

    assert (
        url
        == "http://45.152.66.126:8888/search?q=Jeff+Cavaliere&format=json&language=all"
    )


def test_build_searxng_search_url_accepts_base_url_with_search_path():
    url = _build_searxng_search_url("http://45.152.66.126:8888/search", "Jeff Cavaliere")

    assert (
        url
        == "http://45.152.66.126:8888/search?q=Jeff+Cavaliere&format=json&language=all"
    )


def test_executor_uses_tavily_embedded_text_before_fetching_page(monkeypatch):
    monkeypatch.setattr(
        "app.advisor_builds.research_executor.search_web",
        lambda query, max_results=5: [
            {
                "url": "https://example.com/duan",
                "title": "段永平访谈",
                "summary": "段永平强调长期主义与能力圈。",
                "rawContent": "段永平强调长期主义，不懂不做，重视商业本质，判断时先看能力圈。",
                "searchProvider": "tavily",
            },
        ],
    )
    monkeypatch.setattr(
        "app.advisor_builds.research_executor.fetch_page_text",
        lambda url, max_chars=12000: (_ for _ in ()).throw(
            AssertionError("fetch_page_text should not be called when Tavily raw content exists")
        ),
    )

    result = execute_research_plan(
        {"name": "段永平", "use_case": "商业判断"},
        {
            "advisorType": "public_figure",
            "slots": ["identity", "signature_beliefs", "tone"],
            "publicWebEnabled": True,
            "retrievalBudget": {"maxSources": 3, "maxFetchChars": 12000},
        },
    )

    assert len(result["sources"]) == 1
    assert result["sources"][0]["searchProvider"] == "tavily"
    assert result["sources"][0]["status"] == "ok"
    assert "长期主义" in result["extractions"][0]["beliefs"]


def test_synthesizer_merges_extractions_and_scores_quality():
    result = synthesize_research_assets(
        plan={"advisorType": "public_figure", "slots": ["identity", "signature_beliefs", "tone"]},
        sources=[
            {
                "id": "src_1",
                "url": "https://example.com/duan-1",
                "title": "段永平访谈 1",
                "sourceType": "web",
                "credibility": "high",
                "status": "ok",
                "selected": True,
                "summary": "长期主义与商业判断。",
            },
            {
                "id": "src_2",
                "url": "https://example.com/duan-2",
                "title": "段永平访谈 2",
                "sourceType": "web",
                "credibility": "medium",
                "status": "ok",
                "selected": True,
                "summary": "不懂不做与能力圈。",
            },
        ],
        extractions=[
            {
                "sourceId": "src_1",
                "beliefs": ["长期主义"],
                "patterns": ["先看能力圈"],
                "tone": ["克制"],
                "cases": ["长期投资"],
                "limits": ["不替代法律意见"],
                "supportingSnippets": ["长期主义。"],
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
        request_payload={"name": "段永平", "use_case": "投资与商业判断"},
    )

    assert "长期主义" in result["signals"]["signatureBeliefs"]
    assert "不懂不做" in result["signals"]["signatureBeliefs"]
    assert "先看能力圈" in result["signals"]["decisionPatterns"]
    assert result["signals"]["qualityTier"] == "strong"
    assert result["score"]["overallTier"] == "strong"
    assert result["score"]["coverageScore"] >= 0.6
    assert result["score"]["hallucinationRisk"] <= 0.4


def test_synthesizer_sanitizes_noisy_research_signals_before_profile_generation():
    result = synthesize_research_assets(
        plan={"advisorType": "public_figure", "slots": ["identity", "signature_beliefs", "tone"]},
        sources=[
            {
                "id": "src_1",
                "url": "https://example.com/source-1",
                "title": "有效访谈",
                "sourceType": "web",
                "credibility": "high",
                "status": "ok",
                "selected": True,
                "summary": "强调训练原则。",
            }
        ],
        extractions=[
            {
                "sourceId": "src_1",
                "beliefs": [
                    "31:25 一位以你为核心的顾问，会先倾听和理解你",
                    "先保证动作标准，再逐步提高负荷",
                ],
                "patterns": [
                    "Apple Podcasts Episodes",
                    "先看动作质量，再决定是否加重",
                ],
                "tone": ["直接"],
                "cases": ["相关内容 图表来源"],
                "limits": [],
                "supportingSnippets": [
                    "31:25 一位以你为核心的顾问，会先倾听和理解你",
                    "先保证动作标准，再逐步提高负荷",
                ],
                "sourceQualityNotes": [],
            }
        ],
        request_payload={"name": "Jeff Cavaliere", "use_case": "健身训练建议"},
    )

    assert "31:25 一位以你为核心的顾问，会先倾听和理解你" not in result["signals"]["signatureBeliefs"]
    assert "Apple Podcasts Episodes" not in result["signals"]["decisionPatterns"]
    assert all("31:25" not in item for item in result["signals"]["supportingEvidence"])
    assert "先保证动作标准，再逐步提高负荷" in result["signals"]["signatureBeliefs"]


def test_synthesizer_emits_warnings_for_weak_research():
    result = synthesize_research_assets(
        plan={"advisorType": "custom_or_fictional", "slots": ["identity", "operating_principles"]},
        sources=[],
        extractions=[],
        request_payload={"name": "内部策略顾问", "notes": "基于团队方法论"},
    )

    assert result["signals"]["mode"] == "custom_or_fictional"
    assert result["signals"]["qualityTier"] == "weak"
    assert result["score"]["overallTier"] == "weak"
    assert result["score"]["warnings"]
    assert any("依赖用户输入" in warning for warning in result["score"]["warnings"])
    assert not any("方法论信号" in warning for warning in result["score"]["warnings"])
    assert not any("notBestFor" in warning for warning in result["score"]["warnings"])


def test_synthesizer_keeps_zero_evidence_public_figure_tiers_non_contradictory():
    result = synthesize_research_assets(
        plan={"advisorType": "public_figure", "slots": ["identity", "signature_beliefs", "tone"]},
        sources=[],
        extractions=[],
        request_payload={"name": "段永平"},
    )

    assert result["signals"]["qualityTier"] == "weak"
    assert result["score"]["overallTier"] == "weak"


def test_synthesizer_suppresses_short_source_noise_when_only_one_source():
    result = synthesize_research_assets(
        plan={"advisorType": "public_figure", "slots": ["identity", "signature_beliefs", "tone"]},
        sources=[
            {
                "id": "src_1",
                "url": "https://example.com/brief",
                "title": "Brief note",
                "sourceType": "web",
                "credibility": "medium",
                "status": "ok",
                "selected": True,
                "summary": "简短摘要。",
            }
        ],
        extractions=[
            {
                "sourceId": "src_1",
                "beliefs": [],
                "patterns": [],
                "tone": [],
                "cases": [],
                "limits": [],
                "supportingSnippets": [],
                "sourceQualityNotes": [
                    "来源正文较短，抽取覆盖度有限。",
                    "未识别出明显的信念或方法论表述。",
                ],
            }
        ],
        request_payload={"name": "测试人物"},
    )

    assert any("当前只有 1 个有效来源" in warning for warning in result["score"]["warnings"])
    assert not any("来源正文较短" in warning for warning in result["score"]["warnings"])


def test_synthesizer_allows_custom_advisor_strong_evidence_to_reach_strong_quality_tier():
    result = synthesize_research_assets(
        plan={
            "advisorType": "custom_or_fictional",
            "slots": ["identity", "operating_principles", "tone", "boundaries"],
        },
        sources=[
            {
                "id": "src_1",
                "url": "https://example.com/internal-playbook",
                "title": "内部方法论文档",
                "kind": "user_reference",
                "sourceType": "web",
                "credibility": "high",
                "status": "ok",
                "selected": True,
                "summary": "团队内部策略原则与边界。",
            },
            {
                "id": "src_2",
                "url": "https://example.com/founder-memo",
                "title": "创始人备忘录",
                "kind": "user_reference",
                "sourceType": "web",
                "credibility": "high",
                "status": "ok",
                "selected": True,
                "summary": "决策模式、语气与约束。",
            },
        ],
        extractions=[
            {
                "sourceId": "src_1",
                "beliefs": ["先验证需求，再扩资源投入"],
                "patterns": ["先拆约束，再定动作"],
                "tone": ["直接", "务实"],
                "cases": ["新项目立项"],
                "limits": ["不提供法律意见"],
                "supportingSnippets": ["先验证需求，再扩资源投入。"],
                "sourceQualityNotes": [],
            },
            {
                "sourceId": "src_2",
                "beliefs": ["长期决策优先于短期噪音"],
                "patterns": ["先拆约束，再定动作"],
                "tone": ["直接", "结构化"],
                "cases": ["季度资源取舍"],
                "limits": ["不替代财税结论"],
                "supportingSnippets": ["长期决策优先于短期噪音。"],
                "sourceQualityNotes": [],
            },
        ],
        request_payload={
            "name": "内部策略顾问",
            "notes": "基于团队方法论与 founder memo 构建",
            "best_for": ["项目优先级判断"],
            "not_best_for": ["法律意见"],
        },
    )

    assert result["score"]["overallTier"] == "strong"
    assert result["signals"]["qualityTier"] == "strong"
    assert result["signals"]["qualityTier"] == result["score"]["overallTier"]


def test_workflow_research_synthesize_step_persists_research_score_artifact(tmp_path):
    store = ArtifactStore(tmp_path / "runtime")
    build_id = "ab_test_research_synthesize"
    store.create_build_dirs(build_id)
    job = RuntimeJob(
        id=build_id,
        status="running",
        name="段永平",
        slug="duan-yongping",
        current_step="research_extract",
        error=None,
        request={"name": "段永平", "use_case": "投资与商业判断"},
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    store.write_job(job)
    store.write_artifact_text(build_id, "advisor-mode.txt", "public_figure")
    store.write_artifact_json(
        build_id,
        "research-plan.json",
        {"advisorType": "public_figure", "slots": ["identity", "signature_beliefs", "tone"]},
    )
    store.write_artifact_json(
        build_id,
        "research-sources.json",
        [
            {
                "id": "src_1",
                "url": "https://example.com/duan",
                "title": "段永平访谈",
                "sourceType": "web",
                "credibility": "high",
                "status": "ok",
                "selected": True,
                "summary": "长期主义与能力圈。",
            }
        ],
    )
    store.write_artifact_json(
        build_id,
        "research-extractions.json",
        [
            {
                "sourceId": "src_1",
                "beliefs": ["长期主义"],
                "patterns": ["先看能力圈"],
                "tone": ["克制"],
                "cases": ["长期投资"],
                "limits": [],
                "supportingSnippets": ["长期主义与能力圈。"],
                "sourceQualityNotes": [],
            }
        ],
    )
    workflow = AdvisorBuildWorkflow(
        store=store,
        template_path=tmp_path / "template.md",
        extraction_framework_path=tmp_path / "framework.md",
        max_source_chars=2048,
    )

    workflow.research_synthesize(RuntimeContext(build_id=build_id, job=job))

    persisted_signals = store.read_artifact_json(build_id, "research-signals.json")
    persisted_score = store.read_artifact_json(build_id, "research-score.json")
    research_summary = store.read_artifact_text(build_id, "research-summary.md")

    assert persisted_signals is not None
    assert persisted_signals["signatureBeliefs"] == ["长期主义"]
    assert persisted_score is not None
    assert persisted_score["overallTier"] in {"medium", "strong"}
    assert research_summary is not None
    assert "质量等级" in research_summary


def test_workflow_research_synthesize_handles_corrupt_source_artifacts(tmp_path):
    store = ArtifactStore(tmp_path / "runtime")
    build_id = "ab_test_research_synthesize_corrupt"
    store.create_build_dirs(build_id)
    job = RuntimeJob(
        id=build_id,
        status="running",
        name="段永平",
        slug="duan-yongping",
        current_step="research_extract",
        error=None,
        request={"name": "段永平"},
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    store.write_job(job)
    store.write_artifact_text(build_id, "advisor-mode.txt", "public_figure")
    store.write_artifact_json(
        build_id,
        "research-plan.json",
        {"advisorType": "public_figure", "slots": ["identity", "signature_beliefs", "tone"]},
    )
    store.artifact_path(build_id, "research-sources.json").write_text("{", encoding="utf-8")
    store.artifact_path(build_id, "research-extractions.json").write_text("{", encoding="utf-8")
    workflow = AdvisorBuildWorkflow(
        store=store,
        template_path=tmp_path / "template.md",
        extraction_framework_path=tmp_path / "framework.md",
        max_source_chars=2048,
    )

    workflow.research_synthesize(RuntimeContext(build_id=build_id, job=job))

    persisted_signals = store.read_artifact_json(build_id, "research-signals.json")
    persisted_score = store.read_artifact_json(build_id, "research-score.json")

    assert persisted_signals is not None
    assert persisted_signals["mode"] == "public_figure"
    assert persisted_signals["sourceCount"] == 0
    assert persisted_score is not None
    assert persisted_score["overallTier"] == "weak"


def test_workflow_profile_generate_handles_corrupt_research_artifacts(tmp_path):
    store = ArtifactStore(tmp_path / "runtime")
    build_id = "ab_test_profile_generate_corrupt_research"
    store.create_build_dirs(build_id)
    job = RuntimeJob(
        id=build_id,
        status="running",
        name="段永平",
        slug="duan-yongping",
        current_step="research_synthesize",
        error=None,
        request={"name": "段永平"},
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    store.write_job(job)
    store.write_artifact_text(build_id, "research-summary.md", "# 摘要")
    store.artifact_path(build_id, "research-signals.json").write_text("{", encoding="utf-8")
    store.artifact_path(build_id, "research-score.json").write_text("{", encoding="utf-8")
    store.artifact_path(build_id, "research-sources.json").write_text("{", encoding="utf-8")
    workflow = AdvisorBuildWorkflow(
        store=store,
        template_path=tmp_path / "template.md",
        extraction_framework_path=tmp_path / "framework.md",
        max_source_chars=2048,
    )

    workflow.profile_generate(RuntimeContext(build_id=build_id, job=job))

    profile = store.read_artifact_json(build_id, "profile.json")

    assert isinstance(profile, dict)
    assert profile["routerSummary"]


def test_executor_handles_topic_and_custom_boundaries(monkeypatch):
    captured_queries: list[str] = []
    monkeypatch.setattr(
        "app.advisor_builds.research_executor.search_web",
        lambda query, max_results=5: (
            captured_queries.append(query)
            or [{"url": "https://example.com/framework", "title": "增长框架指南"}]
        ),
    )
    monkeypatch.setattr(
        "app.advisor_builds.research_executor.fetch_page_text",
        lambda url, max_chars=12000: "这个增长框架提供结构化方法和具体步骤，适合产品团队判断优先级。",
    )

    topic_result = execute_research_plan(
        {"name": "Growth Framework Advisor", "focus": "增长框架"},
        {
            "advisorType": "topic_advisor",
            "slots": ["frameworks", "methods", "tone"],
            "publicWebEnabled": True,
            "retrievalBudget": {"maxSources": 2, "maxFetchChars": 12000},
        },
    )
    custom_result = execute_research_plan(
        {"name": "我的内部顾问", "notes": "只基于团队方法论"},
        {
            "advisorType": "custom_or_fictional",
            "slots": ["identity", "operating_principles"],
            "publicWebEnabled": False,
            "retrievalBudget": {"maxSources": 2, "maxFetchChars": 12000},
        },
    )

    assert len(topic_result["sources"]) == 1
    assert topic_result["extractions"][0]["patterns"]
    assert captured_queries and "framework" in captured_queries[0].lower()
    assert custom_result == {"sources": [], "extractions": []}


def test_executor_degrades_cleanly_when_search_returns_dirty_values(monkeypatch):
    monkeypatch.setattr(
        "app.advisor_builds.research_executor.search_web",
        lambda query, max_results=5: None,
    )
    monkeypatch.setattr(
        "app.advisor_builds.research_executor.fetch_page_text",
        lambda url, max_chars=12000: (_ for _ in ()).throw(AssertionError("should not fetch")),
    )

    none_result = execute_research_plan(
        {"name": "段永平"},
        {
            "advisorType": "public_figure",
            "publicWebEnabled": True,
            "retrievalBudget": {"maxSources": 2, "maxFetchChars": 12000},
        },
    )

    monkeypatch.setattr(
        "app.advisor_builds.research_executor.search_web",
        lambda query, max_results=5: {"url": "https://example.com/not-a-list"},
    )
    dict_result = execute_research_plan(
        {"name": "段永平"},
        {
            "advisorType": "public_figure",
            "publicWebEnabled": True,
            "retrievalBudget": {"maxSources": 2, "maxFetchChars": 12000},
        },
    )

    assert none_result == {"sources": [], "extractions": []}
    assert dict_result == {"sources": [], "extractions": []}


def test_workflow_research_extract_persists_research_extractions_artifact(
    tmp_path, monkeypatch
):
    store = ArtifactStore(tmp_path / "runtime")
    build_id = "ab_test_research_extract_assets"
    store.create_build_dirs(build_id)
    job = RuntimeJob(
        id=build_id,
        status="running",
        name="段永平",
        slug="duan-yongping",
        current_step="research_extract",
        error=None,
        request={"name": "段永平", "use_case": "投资与商业判断"},
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    store.write_job(job)
    store.write_artifact_text(build_id, "advisor-mode.txt", "public_figure")
    store.write_artifact_json(
        build_id,
        "research-plan.json",
        {
            "advisorType": "public_figure",
            "slots": ["identity", "signature_beliefs", "tone"],
            "publicWebEnabled": True,
            "retrievalBudget": {"maxSources": 3, "maxFetchChars": 12000},
        },
    )
    monkeypatch.setattr(
        "app.advisor_builds.workflow.execute_research_plan",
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
                    "summary": "长期主义与能力圈。",
                }
            ],
            "extractions": [
                {
                    "sourceId": "src_1",
                    "beliefs": ["长期主义", "不懂不做"],
                    "patterns": ["判断时先看能力圈"],
                    "tone": ["克制"],
                    "cases": [],
                    "limits": [],
                    "supportingSnippets": ["长期主义与能力圈。"],
                    "sourceQualityNotes": [],
                }
            ],
        },
    )
    workflow = AdvisorBuildWorkflow(
        store=store,
        template_path=tmp_path / "template.md",
        extraction_framework_path=tmp_path / "framework.md",
        max_source_chars=2048,
    )

    workflow.research_extract(RuntimeContext(build_id=build_id, job=job))

    persisted_sources = store.read_artifact_json(build_id, "research-sources.json")
    persisted_extractions = store.read_artifact_json(build_id, "research-extractions.json")

    assert persisted_sources is not None
    assert any(source["url"] == "https://example.com/duan" for source in persisted_sources)
    assert any(
        str(source["url"]).startswith("local://heuristic") for source in persisted_sources
    )
    assert persisted_extractions == [
        {
            "sourceId": "src_1",
            "beliefs": ["长期主义", "不懂不做"],
            "patterns": ["判断时先看能力圈"],
            "tone": ["克制"],
            "cases": [],
            "limits": [],
            "supportingSnippets": ["长期主义与能力圈。"],
            "sourceQualityNotes": [],
        }
    ]


def test_workflow_research_extract_degrades_when_executor_raises(tmp_path, monkeypatch):
    store = ArtifactStore(tmp_path / "runtime")
    build_id = "ab_test_research_extract_degraded"
    store.create_build_dirs(build_id)
    job = RuntimeJob(
        id=build_id,
        status="running",
        name="段永平",
        slug="duan-yongping",
        current_step="research_extract",
        error=None,
        request={"name": "段永平"},
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    store.write_job(job)
    store.write_artifact_text(build_id, "advisor-mode.txt", "public_figure")
    store.write_artifact_json(
        build_id,
        "research-plan.json",
        {
            "advisorType": "public_figure",
            "slots": ["identity", "signature_beliefs", "tone"],
            "publicWebEnabled": True,
            "retrievalBudget": {"maxSources": 3, "maxFetchChars": 12000},
        },
    )
    monkeypatch.setattr(
        "app.advisor_builds.workflow.execute_research_plan",
        lambda request_payload, plan: (_ for _ in ()).throw(RuntimeError("search down")),
    )
    workflow = AdvisorBuildWorkflow(
        store=store,
        template_path=tmp_path / "template.md",
        extraction_framework_path=tmp_path / "framework.md",
        max_source_chars=2048,
    )

    workflow.research_extract(RuntimeContext(build_id=build_id, job=job))
    workflow.research_synthesize(RuntimeContext(build_id=build_id, job=job))

    persisted_sources = store.read_artifact_json(build_id, "research-sources.json")
    persisted_extractions = store.read_artifact_json(build_id, "research-extractions.json")
    persisted_summary = store.read_artifact_text(build_id, "research-summary.md")
    persisted_signals = store.read_artifact_json(build_id, "research-signals.json")
    events = store.read_events(build_id)

    assert persisted_sources is not None
    assert any(
        str(source["url"]).startswith("local://heuristic") for source in persisted_sources
    )
    assert persisted_extractions == []
    assert persisted_summary is not None
    assert persisted_signals is not None
    assert persisted_signals["mode"] == "public_figure"
    assert any(event.step == "parallel_research_degraded" for event in events)


def test_duplicate_url_merge_preserves_executor_source_mapping(tmp_path, monkeypatch):
    store = ArtifactStore(tmp_path / "runtime")
    build_id = "ab_test_duplicate_source_merge"
    store.create_build_dirs(build_id)
    job = RuntimeJob(
        id=build_id,
        status="running",
        name="段永平",
        slug="duan-yongping",
        current_step="research_extract",
        error=None,
        request={"name": "段永平"},
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    store.write_job(job)
    store.write_sources(
        build_id,
        [
            {
                "url": "https://example.com/duan",
                "title": "用户参考资料",
                "summary": "用户手动提供的参考摘要",
                "status": "ok",
            }
        ],
    )
    store.write_artifact_text(build_id, "advisor-mode.txt", "public_figure")
    store.write_artifact_json(
        build_id,
        "research-plan.json",
        {
            "advisorType": "public_figure",
            "slots": ["identity", "signature_beliefs", "tone"],
            "publicWebEnabled": True,
            "retrievalBudget": {"maxSources": 3, "maxFetchChars": 12000},
        },
    )
    workflow = AdvisorBuildWorkflow(
        store=store,
        template_path=tmp_path / "template.md",
        extraction_framework_path=tmp_path / "framework.md",
        max_source_chars=2048,
    )

    monkeypatch.setattr(
        "app.advisor_builds.workflow.execute_research_plan",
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
                    "summary": "长期主义与能力圈。",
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
                    "supportingSnippets": ["长期主义与能力圈。"],
                    "sourceQualityNotes": [],
                }
            ],
        },
    )
    workflow.research_extract(RuntimeContext(build_id=build_id, job=job))

    persisted_sources = store.read_artifact_json(build_id, "research-sources.json")
    persisted_extractions = store.read_artifact_json(build_id, "research-extractions.json")

    assert persisted_sources is not None
    assert persisted_extractions is not None
    matched_sources = [
        source for source in persisted_sources if source["url"] == "https://example.com/duan"
    ]
    assert len(matched_sources) == 1
    assert matched_sources[0]["id"] == "src_1"
    assert matched_sources[0]["sourceType"] == "web"
    assert persisted_extractions[0]["sourceId"] == matched_sources[0]["id"]


def test_duplicate_url_merge_keeps_successful_user_reference_when_executor_failed(
    tmp_path, monkeypatch
):
    store = ArtifactStore(tmp_path / "runtime")
    build_id = "ab_test_duplicate_source_failed_executor"
    store.create_build_dirs(build_id)
    job = RuntimeJob(
        id=build_id,
        status="running",
        name="段永平",
        slug="duan-yongping",
        current_step="research_extract",
        error=None,
        request={"name": "段永平", "reference_urls": ["https://example.com/duan"]},
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    store.write_job(job)
    store.write_sources(
        build_id,
        [
            {
                "url": "https://example.com/duan",
                "title": "用户参考资料",
                "summary": "用户已成功提供的参考摘要",
                "status": "ok",
            }
        ],
    )
    store.write_artifact_text(build_id, "advisor-mode.txt", "public_figure")
    store.write_artifact_json(
        build_id,
        "research-plan.json",
        {
            "advisorType": "public_figure",
            "slots": ["identity", "signature_beliefs", "tone"],
            "publicWebEnabled": True,
            "retrievalBudget": {"maxSources": 3, "maxFetchChars": 12000},
        },
    )
    workflow = AdvisorBuildWorkflow(
        store=store,
        template_path=tmp_path / "template.md",
        extraction_framework_path=tmp_path / "framework.md",
        max_source_chars=2048,
    )

    monkeypatch.setattr(
        "app.advisor_builds.workflow.execute_research_plan",
        lambda request_payload, plan: {
            "sources": [
                {
                    "id": "src_1",
                    "url": "https://example.com/duan",
                    "title": "段永平访谈抓取失败",
                    "sourceType": "web",
                    "credibility": "medium",
                    "status": "failed",
                    "selected": False,
                    "summary": "读取失败：timeout",
                }
            ],
            "extractions": [],
        },
    )

    workflow.research_extract(RuntimeContext(build_id=build_id, job=job))
    workflow.research_synthesize(RuntimeContext(build_id=build_id, job=job))

    persisted_sources = store.read_artifact_json(build_id, "research-sources.json")
    persisted_signals = store.read_artifact_json(build_id, "research-signals.json")
    persisted_summary = store.read_artifact_text(build_id, "research-summary.md")

    assert persisted_sources is not None
    matched_sources = [
        source for source in persisted_sources if source["url"] == "https://example.com/duan"
    ]
    assert len(matched_sources) == 1
    assert matched_sources[0]["id"] == "src_1"
    assert matched_sources[0]["sourceType"] == "web"
    assert matched_sources[0]["status"] == "ok"
    assert matched_sources[0]["summary"] == "用户已成功提供的参考摘要"
    assert persisted_signals is not None
    assert persisted_signals["sourceCount"] == 1
    assert persisted_summary is not None
    assert "已记录真实证据来源数：1" in persisted_summary
    assert "用户已成功提供的参考摘要" in persisted_summary


def test_research_extract_treats_invalid_research_plan_json_as_empty(tmp_path):
    store = ArtifactStore(tmp_path / "runtime")
    build_id = "ab_test_invalid_research_plan"
    store.create_build_dirs(build_id)
    job = RuntimeJob(
        id=build_id,
        status="running",
        name="段永平",
        slug="duan-yongping",
        current_step="research_extract",
        error=None,
        request={"name": "段永平"},
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    store.write_job(job)
    store.write_artifact_text(build_id, "advisor-mode.txt", "public_figure")
    store.artifact_path(build_id, "research-plan.json").write_text("{", encoding="utf-8")
    workflow = AdvisorBuildWorkflow(
        store=store,
        template_path=tmp_path / "template.md",
        extraction_framework_path=tmp_path / "framework.md",
        max_source_chars=2048,
    )

    workflow.research_extract(RuntimeContext(build_id=build_id, job=job))
    workflow.research_synthesize(RuntimeContext(build_id=build_id, job=job))

    persisted_signals = store.read_artifact_json(build_id, "research-signals.json")

    assert persisted_signals is not None
    assert persisted_signals["mode"] == "public_figure"
    assert persisted_signals["advisorType"] == "public_figure"
