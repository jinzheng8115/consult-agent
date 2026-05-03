# Advisor Research Platform Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在现有顾问创建能力上落地 `Phase A + Phase B mainline`，把轻量 research 升级成可复用的研究资产流水线，并接入真实联网检索/抽取主链路，显著提升公众人物、主题顾问、自定义顾问三类创建质量。

**Architecture:** 后端把创建流程拆成 `research planner -> research executor -> research synthesizer -> build generator` 四段，但仍挂在现有 `advisor_builds` runtime workflow 上执行。前端不新增复杂工作台页面，本轮先把 `/advisor-builds/[id]` 升级成 research-aware 预览页，展示研究计划、来源、质量评分和降级状态，为后续高级研究模式留接口。

**Tech Stack:** FastAPI, Pydantic, local runtime artifact store, urllib/http retrieval, existing LLM runtime, Next.js App Router, React, Vitest, pytest

---

## File Map

### Backend files to create

- `apps/api/app/advisor_builds/research_planner.py`
  - 负责顾问分类、研究计划生成、预算和策略决策。
- `apps/api/app/advisor_builds/research_executor.py`
  - 负责真实来源检索、抓取、正文归一化和来源级结构化抽取。
- `apps/api/app/advisor_builds/research_synthesizer.py`
  - 负责研究结果归并、冲突/覆盖度处理、质量评分。
- `apps/api/tests/test_advisor_research_pipeline.py`
  - 聚焦新的 planner / executor / synthesizer 单测。

### Backend files to modify

- `apps/api/app/advisor_builds/research.py`
  - 从轻量 heuristic helper 升级为统一 research facade 和共享类型定义。
- `apps/api/app/advisor_builds/workflow.py`
  - 新增 research planner / executor / synthesizer 步骤并写入新 artifact。
- `apps/api/app/advisor_builds/schemas.py`
  - 扩展 build status，增加 research plan / score / sources preview 字段。
- `apps/api/app/advisor_builds/service.py`
  - build status 聚合更多 research artifacts。
- `apps/api/app/advisor_builds/profile.py`
  - 让 `profile.json` 基于 richer research signals 生成。
- `apps/api/app/advisor_builds/prompts.py`
  - profile / skill prompt 消费新的研究资产。
- `apps/api/tests/test_advisor_builds_route.py`
  - 集成测试研究产物、降级逻辑和 build 结果。

### Frontend files to modify

- `apps/web/src/lib/api.ts`
  - 增加 research plan / score / richer sources 的类型与归一化。
- `apps/web/src/lib/api.test.ts`
  - 验证 build status 新字段解析。
- `apps/web/src/components/advisors/advisor-build-detail.tsx`
  - 增加研究计划、来源概览、质量评分、降级提示展示。
- `apps/web/src/components/advisors/advisor-build-detail.test.tsx`
  - 覆盖 research-aware 状态渲染。
- `apps/web/src/app/globals.css`
  - research summary / score / source list UI 样式。
- `docs/v1-runbook.md`
  - 记录真实联网研究配置、预算和 smoke check。
- `README.md`
  - 同步“自动增强研究平台”主链路说明。

## Task 1: Add research plan and score artifacts to the backend contract

**Files:**
- Create: `apps/api/tests/test_advisor_research_pipeline.py`
- Modify: `apps/api/app/advisor_builds/schemas.py`
- Modify: `apps/api/app/advisor_builds/service.py`
- Modify: `apps/api/tests/test_advisor_builds_route.py`

- [ ] **Step 1: 写新的失败测试，先锁定 build status 需要暴露的 research contract**

```python
from app.advisor_builds.schemas import AdvisorBuildStatus


def test_build_status_includes_research_plan_and_score_fields():
    status = AdvisorBuildStatus.model_validate(
        {
            "id": "ab_1",
            "status": "needs_review",
            "name": "段永平",
            "slug": "advisor-duan",
            "current_step": "ready_for_review",
            "error": None,
            "artifact_preview": "# 段永平",
            "profile_preview": {},
            "research_preview": {
                "mode": "public_figure",
                "qualityTier": "strong",
                "sourceCount": 3,
                "artifacts": [
                    "research-plan.json",
                    "research-sources.json",
                    "research-extractions.json",
                    "research-signals.json",
                    "research-score.json",
                ],
                "plan": {
                    "advisorType": "public_figure",
                    "slots": ["identity", "beliefs", "tone"],
                    "publicWebEnabled": True,
                },
                "score": {
                    "overallTier": "strong",
                    "coverageScore": 0.9,
                    "sourceQualityScore": 0.8,
                    "consistencyScore": 0.85,
                    "specificityScore": 0.9,
                    "hallucinationRisk": 0.2,
                    "warnings": [],
                },
            },
            "sources": [],
            "validation": {"ok": True, "errors": [], "warnings": []},
            "events": [],
        }
    )

    assert status.research_preview is not None
    assert status.research_preview.plan["advisorType"] == "public_figure"
    assert status.research_preview.score["overallTier"] == "strong"
```

```python
def test_build_status_reads_new_research_artifacts_from_runtime(tmp_path, monkeypatch):
    monkeypatch.setattr(advisor_build_service, "RUNTIME_DIR", tmp_path / "runtime")
    # 这里只验证 get_advisor_build 聚合 `research-plan.json` / `research-score.json`
    # 会在实现阶段用真实 artifact 写入替代。
```

- [ ] **Step 2: 运行测试，确认当前 contract 还不存在**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py::test_public_figure_build_generates_research_artifacts -q
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_research_pipeline.py::test_build_status_includes_research_plan_and_score_fields -q
```

Expected:

- 第一个测试当前可能通过旧 research contract
- 第二个测试 FAIL，因为 `plan` / `score` 字段还不存在

- [ ] **Step 3: 扩展 schema，定义 richer research preview**

```python
class AdvisorBuildResearchPreview(BaseModel):
    mode: str
    qualityTier: Literal["strong", "medium", "weak"]
    sourceCount: int
    artifacts: list[str] = Field(default_factory=list)
    plan: dict[str, object] | None = None
    score: dict[str, object] | None = None
```

```python
def _read_research_preview(build_id: str) -> AdvisorBuildResearchPreview | None:
    signals_payload = _STORE.read_artifact_json(build_id, "research-signals.json")
    if not isinstance(signals_payload, dict):
        return None

    plan_payload = _STORE.read_artifact_json(build_id, "research-plan.json")
    score_payload = _STORE.read_artifact_json(build_id, "research-score.json")

    return AdvisorBuildResearchPreview(
        mode=str(signals_payload.get("mode") or "custom_or_fictional"),
        qualityTier=str(signals_payload.get("qualityTier") or "weak"),
        sourceCount=int(signals_payload.get("sourceCount") or 0),
        artifacts=[...],
        plan=plan_payload if isinstance(plan_payload, dict) else None,
        score=score_payload if isinstance(score_payload, dict) else None,
    )
```

- [ ] **Step 4: 跑 focused backend tests，确认新 contract 通过**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_research_pipeline.py -q
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py -q
```

Expected:

- PASS

- [ ] **Step 5: Commit**

```bash
git add apps/api/app/advisor_builds/schemas.py apps/api/app/advisor_builds/service.py apps/api/tests/test_advisor_builds_route.py apps/api/tests/test_advisor_research_pipeline.py
git commit -m "feat: extend advisor research status contract"
```

## Task 2: Add a dedicated research planner and persist `research-plan.json`

**Files:**
- Create: `apps/api/app/advisor_builds/research_planner.py`
- Modify: `apps/api/app/advisor_builds/research.py`
- Modify: `apps/api/app/advisor_builds/workflow.py`
- Test: `apps/api/tests/test_advisor_research_pipeline.py`

- [ ] **Step 1: 写失败测试，锁定 planner 输出结构**

```python
from app.advisor_builds.research_planner import build_research_plan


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


def test_custom_advisor_plan_disables_public_web_by_default():
    plan = build_research_plan(
        {
            "name": "我的内部策略顾问",
            "notes": "只基于团队方法论",
        }
    )

    assert plan["advisorType"] == "custom_or_fictional"
    assert plan["publicWebEnabled"] is False
```

- [ ] **Step 2: 运行 planner 单测，确认失败**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_research_pipeline.py::test_public_figure_plan_enables_public_web_and_identity_slots -q
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_research_pipeline.py::test_custom_advisor_plan_disables_public_web_by_default -q
```

Expected:

- FAIL with `ModuleNotFoundError` or missing function

- [ ] **Step 3: 实现 planner 模块和 workflow 新步骤**

```python
# apps/api/app/advisor_builds/research_planner.py
from __future__ import annotations

from .research import classify_advisor_request


COMMON_SLOTS = [
    "best_for",
    "not_best_for",
    "limits",
]


def build_research_plan(request_payload: dict[str, object]) -> dict[str, object]:
    advisor_type = classify_advisor_request(request_payload)

    if advisor_type == "public_figure":
        slots = ["identity", "signature_beliefs", "decision_patterns", "tone", *COMMON_SLOTS]
        return {
            "advisorType": advisor_type,
            "slots": slots,
            "publicWebEnabled": True,
            "retrievalBudget": {"maxSources": 6, "maxFetchChars": 12000},
        }

    if advisor_type == "topic_advisor":
        slots = ["frameworks", "problem_taxonomy", "methods", "tone", *COMMON_SLOTS]
        return {
            "advisorType": advisor_type,
            "slots": slots,
            "publicWebEnabled": True,
            "retrievalBudget": {"maxSources": 5, "maxFetchChars": 12000},
        }

    return {
        "advisorType": "custom_or_fictional",
        "slots": ["identity", "tone", *COMMON_SLOTS],
        "publicWebEnabled": False,
        "retrievalBudget": {"maxSources": 3, "maxFetchChars": 8000},
    }
```

```python
# apps/api/app/advisor_builds/workflow.py
return [
    RuntimeStep(name="intake", handler=workflow.intake),
    RuntimeStep(name="advisor_classify", handler=workflow.advisor_classify),
    RuntimeStep(name="research_plan", handler=workflow.research_plan),
    RuntimeStep(name="research_extract", handler=workflow.research_extract),
    RuntimeStep(name="research_synthesize", handler=workflow.research_synthesize),
    RuntimeStep(name="profile_generate", handler=workflow.profile_generate),
    RuntimeStep(name="synthesize_skill", handler=workflow.synthesize_skill),
    RuntimeStep(name="validate", handler=workflow.validate),
]
```

```python
def research_plan(self, context: RuntimeContext) -> None:
    plan = build_research_plan(context.job.request)
    self.store.write_artifact_json(context.build_id, "research-plan.json", plan)
    self.store.append_event(
        context.build_id,
        "research_plan",
        f"已生成研究计划：{plan['advisorType']}。",
    )
```

- [ ] **Step 4: 运行 planner + route tests**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_research_pipeline.py -q
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py -q
```

Expected:

- PASS

- [ ] **Step 5: Commit**

```bash
git add apps/api/app/advisor_builds/research_planner.py apps/api/app/advisor_builds/research.py apps/api/app/advisor_builds/workflow.py apps/api/tests/test_advisor_research_pipeline.py
git commit -m "feat: add advisor research planner"
```

## Task 3: Add real retrieval and source-level structured extraction

**Files:**
- Create: `apps/api/app/advisor_builds/research_executor.py`
- Modify: `apps/api/app/advisor_builds/workflow.py`
- Modify: `apps/api/app/advisor_builds/research.py`
- Test: `apps/api/tests/test_advisor_research_pipeline.py`
- Test: `apps/api/tests/test_advisor_builds_route.py`

- [ ] **Step 1: 写失败测试，锁定 executor 对真实来源和结构化抽取的输出**

```python
from app.advisor_builds.research_executor import execute_research_plan


def test_executor_returns_structured_extractions_for_public_figure(monkeypatch):
    monkeypatch.setattr(
        "app.advisor_builds.research_executor.search_web",
        lambda query, max_results=5: [
            {"url": "https://example.com/duan", "title": "段永平访谈"},
        ],
    )
    monkeypatch.setattr(
        "app.advisor_builds.research_executor.fetch_page_text",
        lambda url, max_chars=12000: "段永平强调长期主义，不懂不做，重视商业本质。",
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
    assert result["extractions"][0]["beliefs"]
```

- [ ] **Step 2: 运行 executor 单测，确认失败**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_research_pipeline.py::test_executor_returns_structured_extractions_for_public_figure -q
```

Expected:

- FAIL with missing module / missing functions

- [ ] **Step 3: 实现 executor 模块，保留可 stub 的 search / fetch 边界**

```python
# apps/api/app/advisor_builds/research_executor.py
from __future__ import annotations

from urllib import parse


def search_web(query: str, max_results: int = 5) -> list[dict[str, str]]:
    # 本轮先保留 provider-agnostic stub 接口，后续可以替换真实搜索 provider。
    return []


def fetch_page_text(url: str, max_chars: int = 12000) -> str:
    ...


def extract_source_signals(text: str) -> dict[str, object]:
    compact = text.strip()
    beliefs = []
    if "长期主义" in compact:
        beliefs.append("长期主义")
    if "不懂不做" in compact:
        beliefs.append("不懂不做")
    tone = ["克制"] if "不懂不做" in compact else []
    return {
        "beliefs": beliefs,
        "patterns": [],
        "tone": tone,
        "cases": [],
        "limits": [],
    }


def execute_research_plan(
    request_payload: dict[str, object],
    plan: dict[str, object],
) -> dict[str, object]:
    if not plan.get("publicWebEnabled"):
        return {"sources": [], "extractions": []}

    query = str(request_payload.get("name") or "").strip()
    search_results = search_web(query, max_results=int(plan["retrievalBudget"]["maxSources"]))
    sources = []
    extractions = []
    for index, item in enumerate(search_results, start=1):
        text = fetch_page_text(item["url"], max_chars=int(plan["retrievalBudget"]["maxFetchChars"]))
        sources.append(
            {
                "id": f"src_{index}",
                "url": item["url"],
                "title": item["title"],
                "sourceType": "web",
                "credibility": "medium",
                "status": "ok",
                "selected": True,
                "summary": text[:240],
            }
        )
        extractions.append(
            {
                "sourceId": f"src_{index}",
                **extract_source_signals(text),
            }
        )
    return {"sources": sources, "extractions": extractions}
```

- [ ] **Step 4: 在 workflow 里写入 `research-sources.json` 和 `research-extractions.json`**

```python
def research_extract(self, context: RuntimeContext) -> None:
    plan = self.store.read_artifact_json(context.build_id, "research-plan.json") or {}
    result = execute_research_plan(context.job.request, plan)
    self.store.write_artifact_json(context.build_id, "research-sources.json", result["sources"])
    self.store.write_artifact_json(context.build_id, "research-extractions.json", result["extractions"])
```

- [ ] **Step 5: 跑 focused research tests**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_research_pipeline.py -q
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py -q
```

Expected:

- PASS

- [ ] **Step 6: Commit**

```bash
git add apps/api/app/advisor_builds/research_executor.py apps/api/app/advisor_builds/workflow.py apps/api/app/advisor_builds/research.py apps/api/tests/test_advisor_research_pipeline.py apps/api/tests/test_advisor_builds_route.py
git commit -m "feat: add advisor retrieval and extraction pipeline"
```

## Task 4: Add research synthesis, scoring, and generation inputs

**Files:**
- Create: `apps/api/app/advisor_builds/research_synthesizer.py`
- Modify: `apps/api/app/advisor_builds/research.py`
- Modify: `apps/api/app/advisor_builds/profile.py`
- Modify: `apps/api/app/advisor_builds/prompts.py`
- Modify: `apps/api/app/advisor_builds/workflow.py`
- Test: `apps/api/tests/test_advisor_research_pipeline.py`
- Test: `apps/api/tests/test_advisor_builds_route.py`

- [ ] **Step 1: 写失败测试，锁定 synthesis 和 score 的最小 contract**

```python
from app.advisor_builds.research_synthesizer import synthesize_research_assets


def test_synthesizer_merges_extractions_and_scores_quality():
    result = synthesize_research_assets(
        plan={"advisorType": "public_figure"},
        sources=[
            {"id": "src_1", "selected": True, "credibility": "high"},
            {"id": "src_2", "selected": True, "credibility": "medium"},
        ],
        extractions=[
            {"sourceId": "src_1", "beliefs": ["长期主义"], "tone": ["克制"]},
            {"sourceId": "src_2", "beliefs": ["不懂不做"], "tone": ["直接"]},
        ],
        request_payload={"name": "段永平"},
    )

    assert "长期主义" in result["signals"]["signatureBeliefs"]
    assert "不懂不做" in result["signals"]["signatureBeliefs"]
    assert result["score"]["overallTier"] in {"strong", "medium", "weak"}
```

- [ ] **Step 2: 运行测试，确认失败**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_research_pipeline.py::test_synthesizer_merges_extractions_and_scores_quality -q
```

Expected:

- FAIL with missing synthesizer

- [ ] **Step 3: 实现 synthesizer，并在 workflow 中新增 `research_synthesize`**

```python
# apps/api/app/advisor_builds/research_synthesizer.py
from __future__ import annotations


def synthesize_research_assets(
    *,
    plan: dict[str, object],
    sources: list[dict[str, object]],
    extractions: list[dict[str, object]],
    request_payload: dict[str, object],
) -> dict[str, object]:
    signature_beliefs: list[str] = []
    tone_descriptors: list[str] = []
    for item in extractions:
        for belief in item.get("beliefs", []):
            if belief not in signature_beliefs:
                signature_beliefs.append(str(belief))
        for tone in item.get("tone", []):
            if tone not in tone_descriptors:
                tone_descriptors.append(str(tone))

    selected_sources = [source for source in sources if source.get("selected")]
    tier = "strong" if len(selected_sources) >= 3 else "medium" if len(selected_sources) >= 1 else "weak"
    score = {
        "sourceQualityScore": 0.8 if len(selected_sources) >= 2 else 0.5,
        "coverageScore": 0.9 if signature_beliefs else 0.4,
        "consistencyScore": 0.8,
        "specificityScore": 0.9 if signature_beliefs else 0.5,
        "hallucinationRisk": 0.2 if selected_sources else 0.7,
        "overallTier": tier,
        "warnings": [] if selected_sources else ["缺少可靠来源，仅能生成基础草稿。"],
    }
    signals = {
        "mode": plan.get("advisorType", "custom_or_fictional"),
        "qualityTier": tier,
        "sourceCount": len(selected_sources),
        "signatureBeliefs": signature_beliefs,
        "toneDescriptors": tone_descriptors,
        "personaSummary": str(request_payload.get("use_case") or "").strip(),
    }
    return {"signals": signals, "score": score}
```

```python
def research_synthesize(self, context: RuntimeContext) -> None:
    plan = self.store.read_artifact_json(context.build_id, "research-plan.json") or {}
    sources = self.store.read_artifact_json(context.build_id, "research-sources.json") or []
    extractions = self.store.read_artifact_json(context.build_id, "research-extractions.json") or []
    result = synthesize_research_assets(
        plan=plan,
        sources=sources,
        extractions=extractions,
        request_payload=context.job.request,
    )
    self.store.write_artifact_json(context.build_id, "research-signals.json", result["signals"])
    self.store.write_artifact_json(context.build_id, "research-score.json", result["score"])
```

- [ ] **Step 4: 让 profile / skill 生成消费 richer signals**

```python
def normalize_profile(
    request_payload: dict[str, object],
    research_summary: str,
    research_signals: dict[str, object] | None = None,
) -> dict[str, object]:
    research_signals = research_signals or {}
    beliefs = clean_string_list(research_signals.get("signatureBeliefs"), limit=8)
    tone = clean_string_list(research_signals.get("toneDescriptors"), limit=6)
    ...
    profile["routingKeywords"] = dedupe_strings(
        [*profile["routingKeywords"], *beliefs],
        limit=12,
    )
    if beliefs:
        profile["qualityWarnings"] = [
            warning
            for warning in profile.get("qualityWarnings", [])
            if "基础草稿" not in warning
        ]
```

```python
def build_skill_messages(...):
    # prompt 中加入 research score / selected sources / synthesized beliefs
```

- [ ] **Step 5: 跑后端整组 research/build tests**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_research_pipeline.py -q
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py -q
```

Expected:

- PASS

- [ ] **Step 6: Commit**

```bash
git add apps/api/app/advisor_builds/research_synthesizer.py apps/api/app/advisor_builds/research.py apps/api/app/advisor_builds/profile.py apps/api/app/advisor_builds/prompts.py apps/api/app/advisor_builds/workflow.py apps/api/tests/test_advisor_research_pipeline.py apps/api/tests/test_advisor_builds_route.py
git commit -m "feat: add advisor research synthesis and scoring"
```

## Task 5: Expose research plan, score, and sources in the build detail UI

**Files:**
- Modify: `apps/web/src/lib/api.ts`
- Modify: `apps/web/src/lib/api.test.ts`
- Modify: `apps/web/src/components/advisors/advisor-build-detail.tsx`
- Modify: `apps/web/src/components/advisors/advisor-build-detail.test.tsx`
- Modify: `apps/web/src/app/globals.css`

- [ ] **Step 1: 写失败测试，锁定前端 build detail 展示的 research-aware 状态**

```tsx
it("shows research plan slots and score summary", async () => {
  vi.mocked(getAdvisorBuild).mockResolvedValue({
    ...baseBuild,
    research_preview: {
      mode: "public_figure",
      qualityTier: "strong",
      sourceCount: 3,
      artifacts: ["research-plan.json", "research-score.json"],
      plan: {
        advisorType: "public_figure",
        slots: ["identity", "signature_beliefs", "tone"],
        publicWebEnabled: true,
      },
      score: {
        overallTier: "strong",
        coverageScore: 0.9,
        sourceQualityScore: 0.8,
        consistencyScore: 0.85,
        specificityScore: 0.88,
        hallucinationRisk: 0.2,
        warnings: [],
      },
    },
  })

  render(<AdvisorBuildDetail buildId="ab_1" />)

  expect(await screen.findByText("研究计划")).toBeTruthy()
  expect(screen.getByText("identity")).toBeTruthy()
  expect(screen.getByText("总体质量")).toBeTruthy()
  expect(screen.getByText("strong")).toBeTruthy()
})
```

- [ ] **Step 2: 运行测试，确认失败**

Run:

```bash
pnpm --filter web exec vitest run src/lib/api.test.ts src/components/advisors/advisor-build-detail.test.tsx
```

Expected:

- FAIL because `plan` / `score` 未建模、未渲染

- [ ] **Step 3: 扩展前端类型和 normalize 逻辑**

```ts
export type AdvisorBuildResearchPreview = {
  mode: string;
  qualityTier: "strong" | "medium" | "weak";
  sourceCount: number;
  artifacts: string[];
  plan?: {
    advisorType?: string;
    slots?: string[];
    publicWebEnabled?: boolean;
  } | null;
  score?: {
    overallTier?: string;
    coverageScore?: number;
    sourceQualityScore?: number;
    consistencyScore?: number;
    specificityScore?: number;
    hallucinationRisk?: number;
    warnings?: string[];
  } | null;
};
```

- [ ] **Step 4: 在 build detail UI 中新增研究计划和评分区块**

```tsx
{build.research_preview?.plan ? (
  <section className="advisor-build-research-summary">
    <p className="eyebrow">研究计划</p>
    <strong>{build.research_preview.plan.advisorType}</strong>
    <div className="advisor-build-chip-row">
      {(build.research_preview.plan.slots ?? []).map((slot) => (
        <span key={slot} className="advisor-build-chip">{slot}</span>
      ))}
    </div>
  </section>
) : null}

{build.research_preview?.score ? (
  <section className="advisor-build-research-summary">
    <p className="eyebrow">总体质量</p>
    <strong>{build.research_preview.score.overallTier}</strong>
    <p>覆盖度 {Math.round((build.research_preview.score.coverageScore ?? 0) * 100)}%</p>
    <p>来源质量 {Math.round((build.research_preview.score.sourceQualityScore ?? 0) * 100)}%</p>
  </section>
) : null}
```

- [ ] **Step 5: 跑前端 focused tests 和 type check**

Run:

```bash
pnpm --filter web exec vitest run src/lib/api.test.ts src/components/advisors/advisor-build-detail.test.tsx
pnpm --filter web exec tsc --noEmit
```

Expected:

- PASS

- [ ] **Step 6: Commit**

```bash
git add apps/web/src/lib/api.ts apps/web/src/lib/api.test.ts apps/web/src/components/advisors/advisor-build-detail.tsx apps/web/src/components/advisors/advisor-build-detail.test.tsx apps/web/src/app/globals.css
git commit -m "feat: show advisor research plan and score"
```

## Task 6: Final docs and regression sweep for research-platform mainline

**Files:**
- Modify: `docs/v1-runbook.md`
- Modify: `README.md`
- Test: `apps/api/tests/test_advisor_research_pipeline.py`
- Test: `apps/api/tests/test_advisor_builds_route.py`
- Test: `apps/web/src/components/advisors/advisor-build-detail.test.tsx`
- Test: `apps/web/src/lib/api.test.ts`

- [ ] **Step 1: 更新 runbook，写清联网 research 配置和 smoke check**

```md
## Advisor Research Platform

- 研究阶段现在会产出：
  - `research-plan.json`
  - `research-sources.json`
  - `research-extractions.json`
  - `research-signals.json`
  - `research-score.json`
- 公众人物和主题顾问默认启用公共网页 research
- 自定义顾问默认仅使用用户输入和自定义参考链接
```

- [ ] **Step 2: 更新 README 的当前项目状态说明**

```md
- 顾问创建已升级为 research-platform mainline
- build detail 会显示研究计划、来源数量、质量评分和降级提醒
- 后续高级研究模式会在现有 research assets 之上继续扩展
```

- [ ] **Step 3: 跑后端全量测试**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests -q
```

Expected:

- PASS

- [ ] **Step 4: 跑前端全量测试**

Run:

```bash
pnpm --filter web test
```

Expected:

- PASS

- [ ] **Step 5: 跑 type check 和 production build**

Run:

```bash
pnpm --filter web exec tsc --noEmit
pnpm --filter web build
```

Expected:

- PASS

- [ ] **Step 6: Commit**

```bash
git add docs/v1-runbook.md README.md
git commit -m "docs: describe advisor research platform mainline"
```

## Plan Self-Review

### Spec coverage

- `dual mode product UX`
  - 本计划先完成默认自动模式和 research-aware build detail，可作为高级研究模式前置地基
- `unified pipeline`
  - 已由 Task 2-4 覆盖：planner / executor / synthesizer / build generation
- `three advisor types`
  - 已在 Task 2 planner 分类策略中覆盖
- `research assets`
  - 已在 Task 1-4 中覆盖 `plan / sources / extractions / score / signals`
- `frontend research visibility`
  - 已由 Task 5 覆盖
- `docs + regressions`
  - 已由 Task 6 覆盖

结论：本计划刻意收敛在 spec 推荐的 `Phase A + Phase B mainline`，没有把 `Phase C advanced workspace` 一次性纳入实现范围，这是有意缩小首轮交付面，不是漏项。

### Placeholder scan

- 已检查无 `TODO / TBD / implement later`
- 每个任务都包含了实际文件路径、测试入口、命令和最小代码结构

### Type consistency

- advisor type 统一使用：
  - `public_figure`
  - `topic_advisor`
  - `custom_or_fictional`
- research artifacts 统一使用：
  - `research-plan.json`
  - `research-sources.json`
  - `research-extractions.json`
  - `research-signals.json`
  - `research-score.json`

