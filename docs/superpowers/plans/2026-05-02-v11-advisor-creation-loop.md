# V1.1 Advisor Creation Loop Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the V1.1 advisor creation loop so a newly created advisor has richer routing metadata, clearer generation quality feedback, and can be used immediately after publishing.

**Status:** Completed and merged into `main` on 2026-05-02. The unchecked task boxes below are retained as the original implementation plan format; current canonical operation and smoke checks live in `docs/v1-runbook.md`.

**Architecture:** Keep the current local Agent Runtime and artifact paths. Add a focused advisor profile helper module for enhanced `profile.json` normalization and quality warnings, extend router profile/retriever inputs without changing the router API schema, and update the H5 creation/detail pages to display and use the new metadata. Preserve compatibility with existing advisors that only have `routerSummary`, `expertise`, and `exampleQuestions`.

**Tech Stack:** FastAPI, Pydantic, local JSON artifacts, pytest, Next.js 16, TypeScript, Vitest, Playwright.

---

## File Structure

- Create `apps/api/app/advisor_builds/profile.py`: enhanced profile normalization, fallback generation, and non-blocking quality warning helpers.
- Modify `apps/api/app/advisor_builds/schemas.py`: accept optional creation hints and expose validation warnings.
- Modify `apps/api/app/advisor_builds/prompts.py`: request V1.1 profile fields from LLM profile generation.
- Modify `apps/api/app/advisor_builds/workflow.py`: use profile helpers and persist `qualityWarnings`.
- Modify `apps/api/app/advisor_router/profiles.py`: add optional V1.1 profile fields to `AdvisorRouterProfile`.
- Modify `apps/api/app/advisor_router/retriever.py`: score `categories`, `bestFor`, `routingKeywords`, `conversationStarters`, and softly down-rank `notBestFor`.
- Modify `apps/api/app/advisor_router/llm_router.py`: include enhanced profile fields in LLM rerank prompt.
- Modify `apps/api/tests/test_advisor_builds_route.py`: cover enhanced profile generation, warnings, and publish/readback.
- Modify `apps/api/tests/test_advisor_router_service.py`: cover routing against a temporary custom enhanced profile.
- Modify `apps/web/src/lib/api.ts`: add request and response types for enhanced profile fields and validation warnings.
- Modify `apps/web/src/lib/api.test.ts`: cover creation payload with optional V1.1 hints.
- Modify `apps/web/src/components/advisors/advisor-build-form.tsx`: collect optional best-for, not-best-for, and category hints.
- Modify `apps/web/src/components/advisors/advisor-build-detail.tsx`: display enhanced profile metadata and quality warnings.
- Add `apps/web/src/components/advisors/advisor-build-detail.test.tsx`: component-level rendering test for enhanced profile fields.
- Modify `apps/web/src/app/personas/[slug]/page.tsx`: show enhanced profile data and starter questions.
- Modify `apps/web/src/app/personas/[slug]/page.test.tsx`: cover enhanced profile rendering.
- Modify `apps/web/src/lib/advisor-catalog.ts`: use custom profile category hints when static catalog copy is absent.
- Modify `apps/web/src/app/advisors/page.test.tsx`: cover custom profile category fallback.
- Modify `docs/v1-runbook.md`: document V1.1 creation loop fields and smoke check.

## Task 1: Backend Enhanced Profile Contract

**Files:**
- Create: `apps/api/app/advisor_builds/profile.py`
- Modify: `apps/api/app/advisor_builds/schemas.py`
- Modify: `apps/api/app/advisor_builds/prompts.py`
- Modify: `apps/api/app/advisor_builds/workflow.py`
- Test: `apps/api/tests/test_advisor_builds_route.py`

- [ ] **Step 1: Write failing tests for enhanced fallback profile and creation hints**

Append these tests to `apps/api/tests/test_advisor_builds_route.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py -q
```

Expected: FAIL because `AdvisorBuildCreateRequest` does not accept `best_for`, `not_best_for`, `categories`, and `AdvisorBuildValidation` has no `warnings` field.

- [ ] **Step 3: Extend advisor build schemas**

Modify `apps/api/app/advisor_builds/schemas.py`:

```python
class AdvisorBuildCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    focus: str | None = Field(default=None, max_length=240)
    use_case: str | None = Field(default=None, max_length=240)
    notes: str | None = Field(default=None, max_length=2000)
    best_for: list[str] = Field(default_factory=list, max_length=8)
    not_best_for: list[str] = Field(default_factory=list, max_length=8)
    categories: list[str] = Field(default_factory=list, max_length=5)
    reference_urls: list[HttpUrl] = Field(default_factory=list, max_length=5)

    @field_validator("name", "focus", "use_case", "notes")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) else value

    @field_validator("best_for", "not_best_for", "categories")
    @classmethod
    def strip_list(cls, value: list[str]) -> list[str]:
        seen: set[str] = set()
        cleaned: list[str] = []
        for item in value:
            normalized = item.strip()
            if normalized and normalized not in seen:
                cleaned.append(normalized[:80])
                seen.add(normalized)
        return cleaned


class AdvisorBuildValidation(BaseModel):
    ok: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
```

- [ ] **Step 4: Persist creation hints in job request**

Modify `create_advisor_build()` in `apps/api/app/advisor_builds/service.py` so the `request` dict includes:

```python
"best_for": payload.best_for,
"not_best_for": payload.not_best_for,
"categories": payload.categories,
```

- [ ] **Step 5: Add enhanced profile helper module**

Create `apps/api/app/advisor_builds/profile.py`:

```python
from __future__ import annotations

from typing import Any


DEFAULT_NOT_BEST_FOR = ["法律意见", "医疗诊断", "实时政策查询"]


def clean_string_list(value: object, *, limit: int, item_limit: int = 80) -> list[str]:
    if isinstance(value, str):
        raw_items = [value]
    elif isinstance(value, list):
        raw_items = value
    else:
        raw_items = []

    cleaned: list[str] = []
    seen: set[str] = set()
    for item in raw_items:
        text = str(item).strip()
        if not text or text in seen:
            continue
        cleaned.append(text[:item_limit])
        seen.add(text)
        if len(cleaned) >= limit:
            break
    return cleaned


def fallback_profile(request_payload: dict[str, object]) -> dict[str, object]:
    name = str(request_payload.get("name") or "自建顾问")
    focus = str(request_payload.get("focus") or "问题分析、决策建议和行动拆解")
    use_case = str(request_payload.get("use_case") or "帮助用户把问题想清楚并形成下一步行动")
    categories = clean_string_list(request_payload.get("categories"), limit=5) or ["更多视角"]
    best_for = clean_string_list(request_payload.get("best_for"), limit=8) or [
        focus,
        use_case,
        f"{name}相关问题分析",
    ]
    not_best_for = clean_string_list(request_payload.get("not_best_for"), limit=8) or DEFAULT_NOT_BEST_FOR
    routing_keywords = clean_string_list(
        [focus, use_case, name, *categories, *best_for],
        limit=12,
    )
    conversation_starters = [
        f"请用{name}的视角帮我分析这个问题。",
        f"如果从{focus}出发，我下一步该怎么做？",
        f"这件事最应该先验证什么？",
    ]

    return {
        "routerSummary": f"适合围绕{name}相关主题，提供{focus}方面的建议。",
        "expertise": clean_string_list([focus, use_case, "思维顾问"], limit=6),
        "exampleQuestions": conversation_starters[:2],
        "categories": categories,
        "bestFor": best_for,
        "notBestFor": not_best_for,
        "routingKeywords": routing_keywords,
        "conversationStarters": conversation_starters,
        "qualityWarnings": build_quality_warnings(
            {
                "categories": categories,
                "bestFor": best_for,
                "notBestFor": not_best_for,
                "routingKeywords": routing_keywords,
                "conversationStarters": conversation_starters,
            },
            request_payload,
        ),
    }


def normalize_profile(payload: object, request_payload: dict[str, object]) -> dict[str, object]:
    fallback = fallback_profile(request_payload)
    if not isinstance(payload, dict):
        return fallback

    profile = {
        "routerSummary": str(payload.get("routerSummary") or fallback["routerSummary"]).strip()[:300],
        "expertise": clean_string_list(payload.get("expertise"), limit=6) or fallback["expertise"],
        "exampleQuestions": clean_string_list(payload.get("exampleQuestions"), limit=4, item_limit=140)
        or fallback["exampleQuestions"],
        "categories": clean_string_list(payload.get("categories"), limit=5) or fallback["categories"],
        "bestFor": clean_string_list(payload.get("bestFor"), limit=8) or fallback["bestFor"],
        "notBestFor": clean_string_list(payload.get("notBestFor"), limit=8) or fallback["notBestFor"],
        "routingKeywords": clean_string_list(payload.get("routingKeywords"), limit=12) or fallback["routingKeywords"],
        "conversationStarters": clean_string_list(
            payload.get("conversationStarters"),
            limit=5,
            item_limit=140,
        )
        or fallback["conversationStarters"],
    }
    profile["qualityWarnings"] = build_quality_warnings(profile, request_payload)
    return profile


def build_quality_warnings(profile: dict[str, Any], request_payload: dict[str, object]) -> list[str]:
    warnings: list[str] = []
    if not request_payload.get("reference_urls"):
        warnings.append("参考资料较少，画像更偏通用方法论。")
    if len(clean_string_list(profile.get("bestFor"), limit=8)) < 2:
        warnings.append("适合场景较少，建议补充这位顾问最擅长处理的问题。")
    if len(clean_string_list(profile.get("notBestFor"), limit=8)) < 2:
        warnings.append("不适合场景较少，建议补充边界以提升路由准确性。")
    if len(clean_string_list(profile.get("routingKeywords"), limit=12)) < 4:
        warnings.append("路由关键词较少，可能影响语义召回。")
    if len(clean_string_list(profile.get("conversationStarters"), limit=5)) < 2:
        warnings.append("推荐开场问题较少，可能影响新用户上手。")
    return warnings
```

- [ ] **Step 6: Update profile prompt**

Modify `build_profile_messages()` in `apps/api/app/advisor_builds/prompts.py` so the system prompt says:

```python
"不要 markdown。字段：routerSummary, expertise, exampleQuestions, "
"categories, bestFor, notBestFor, routingKeywords, conversationStarters。"
```

Also include creation hints in the user prompt:

```python
f"适合场景：{request_payload.get('best_for')}\n"
f"不适合场景：{request_payload.get('not_best_for')}\n"
f"期望分类：{request_payload.get('categories')}\n"
```

- [ ] **Step 7: Use profile helpers in workflow**

Modify `apps/api/app/advisor_builds/workflow.py`:

```python
from .profile import fallback_profile, normalize_profile
```

Remove the existing local `fallback_profile()` and `normalize_profile()` functions from `workflow.py`. Keep `generate_profile()` but make it call imported helpers:

```python
def generate_profile(
    request_payload: dict[str, object],
    research_summary: str,
) -> dict[str, object]:
    provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()
    if provider == "stub":
        return fallback_profile(request_payload)

    try:
        result = create_llm_client(
            model_override=get_setting("ADVISOR_CREATION_MODEL") or None
        ).generate(build_profile_messages(request_payload, research_summary))
        parsed = extract_json_object(result.answer)
        return normalize_profile(parsed, request_payload)
    except Exception:
        return fallback_profile(request_payload)
```

In `AdvisorBuildWorkflow.validate()`, after computing `validation`, copy profile warnings into validation:

```python
profile_warnings = [
    str(item)
    for item in profile.get("qualityWarnings", [])
    if str(item).strip()
]
validation = validation.model_copy(update={"warnings": profile_warnings})
```

Apply the same warning copy after repair validation.

- [ ] **Step 8: Run backend advisor build tests**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py -q
```

Expected: PASS.

- [ ] **Step 9: Commit Task 1**

```bash
git add apps/api/app/advisor_builds/profile.py apps/api/app/advisor_builds/schemas.py apps/api/app/advisor_builds/prompts.py apps/api/app/advisor_builds/workflow.py apps/api/app/advisor_builds/service.py apps/api/tests/test_advisor_builds_route.py
git commit -m "feat: enhance advisor build profiles"
```

## Task 2: Router Uses Enhanced Profile Metadata

**Files:**
- Modify: `apps/api/app/advisor_router/profiles.py`
- Modify: `apps/api/app/advisor_router/retriever.py`
- Modify: `apps/api/app/advisor_router/llm_router.py`
- Test: `apps/api/tests/test_advisor_router_service.py`

- [ ] **Step 1: Write failing router tests**

Append to `apps/api/tests/test_advisor_router_service.py`:

```python
def test_router_profiles_include_enhanced_profile_fields():
    profiles = list_advisor_profiles()
    jobs = next(item for item in profiles if item.slug == "steve-jobs")

    assert isinstance(jobs.categories, list)
    assert isinstance(jobs.bestFor, list)
    assert isinstance(jobs.notBestFor, list)
    assert isinstance(jobs.routingKeywords, list)
    assert isinstance(jobs.conversationStarters, list)


def test_retrieve_candidates_uses_routing_keywords(monkeypatch):
    from app.advisor_router.profiles import AdvisorRouterProfile

    monkeypatch.setattr(
        "app.advisor_router.retriever.list_advisor_profiles",
        lambda: [
            AdvisorRouterProfile(
                name="AI 增长顾问",
                slug="ai-growth-advisor",
                summary="适合 AI 产品增长。",
                routerSummary="适合围绕 AI 产品增长、留存和商业化提供建议。",
                expertise=["产品增长"],
                exampleQuestions=["AI 产品留存低怎么办？"],
                categories=["产品", "增长"],
                bestFor=["AI 产品增长", "用户留存"],
                notBestFor=["医疗诊断"],
                routingKeywords=["AI 产品", "留存", "商业化"],
                conversationStarters=["我的 AI 产品留存低，该先改哪里？"],
            ),
            AdvisorRouterProfile(
                name="通用顾问",
                slug="generic-advisor",
                summary="适合通用问题。",
                routerSummary="适合通用问题。",
            ),
        ],
    )

    candidates = retrieve_candidates("我的 AI 产品留存低，商业化该怎么做？")

    assert candidates[0].slug == "ai-growth-advisor"
    assert candidates[0].score > candidates[1].score
    assert "路由关键词" in candidates[0].reason or "适用场景" in candidates[0].reason


def test_llm_router_prompt_includes_enhanced_fields():
    from app.advisor_router.llm_router import build_llm_router_prompt
    from app.advisor_router.profiles import AdvisorRouterProfile
    from app.advisor_router.schemas import CandidateAdvisor

    prompt = build_llm_router_prompt(
        question="我的 AI 产品留存低怎么办？",
        candidates=[CandidateAdvisor(slug="ai-growth-advisor", score=9.0, reason="test")],
        profiles=[
            AdvisorRouterProfile(
                name="AI 增长顾问",
                slug="ai-growth-advisor",
                summary="适合 AI 产品增长。",
                routerSummary="适合围绕 AI 产品增长、留存和商业化提供建议。",
                expertise=["产品增长"],
                exampleQuestions=["AI 产品留存低怎么办？"],
                categories=["产品", "增长"],
                bestFor=["AI 产品增长", "用户留存"],
                notBestFor=["医疗诊断"],
                routingKeywords=["AI 产品", "留存", "商业化"],
                conversationStarters=["我的 AI 产品留存低，该先改哪里？"],
            )
        ],
        recent_messages=None,
    )

    user_content = prompt[1]["content"]
    assert "categories=产品、增长" in user_content
    assert "bestFor=AI 产品增长、用户留存" in user_content
    assert "notBestFor=医疗诊断" in user_content
    assert "routingKeywords=AI 产品、留存、商业化" in user_content
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_router_service.py -q
```

Expected: FAIL because `AdvisorRouterProfile` does not declare the V1.1 fields and LLM prompt does not include them.

- [ ] **Step 3: Extend AdvisorRouterProfile**

Modify `apps/api/app/advisor_router/profiles.py`:

```python
class AdvisorRouterProfile(BaseModel):
    name: str
    slug: str
    summary: str
    routerSummary: str
    expertise: list[str] = Field(default_factory=list)
    exampleQuestions: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    bestFor: list[str] = Field(default_factory=list)
    notBestFor: list[str] = Field(default_factory=list)
    routingKeywords: list[str] = Field(default_factory=list)
    conversationStarters: list[str] = Field(default_factory=list)
```

Add helper:

```python
def _profile_list(profile: dict[str, object], key: str) -> list[str]:
    value = profile.get(key)
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]
```

In `list_advisor_profiles()`, pass the new fields:

```python
categories=_profile_list(persona_profile, "categories"),
bestFor=_profile_list(persona_profile, "bestFor"),
notBestFor=_profile_list(persona_profile, "notBestFor"),
routingKeywords=_profile_list(persona_profile, "routingKeywords"),
conversationStarters=_profile_list(persona_profile, "conversationStarters"),
```

- [ ] **Step 4: Extend retriever scoring**

Modify `apps/api/app/advisor_router/retriever.py`:

```python
FIELD_WEIGHTS = {
    "routingKeywords": 5.5,
    "bestFor": 5.0,
    "expertise": 4.0,
    "categories": 3.0,
    "exampleQuestions": 3.5,
    "conversationStarters": 3.0,
    "routerSummary": 2.0,
}
```

Update `field_labels` inside `_score_profile()`:

```python
field_labels = {
    "routingKeywords": "路由关键词",
    "bestFor": "适用场景",
    "expertise": "专业领域",
    "categories": "顾问分类",
    "exampleQuestions": "相似问题",
    "conversationStarters": "推荐开场",
    "routerSummary": "顾问摘要",
}
```

After the positive field scoring loop, add non-blocking down-rank logic:

```python
for value in _values(getattr(profile, "notBestFor", None)):
    matched = _matched_term(question, value)
    if not matched:
        continue
    score -= 3.0
    reason = f"命中不适合场景：{matched}"
    if reason not in seen_reasons:
        reasons.append(reason)
        seen_reasons.add(reason)
```

Keep sorting unchanged.

- [ ] **Step 5: Extend LLM router prompt**

Modify candidate line construction in `apps/api/app/advisor_router/llm_router.py`:

```python
def _join(values: list[str]) -> str:
    return "、".join(values) if values else "无"
```

Use it in `candidate_lines.append()`:

```python
candidate_lines.append(
    "- "
    f"slug={candidate.slug}; "
    f"displayName={profile.name}; "
    f"routerSummary={profile.routerSummary}; "
    f"expertise={_join(profile.expertise)}; "
    f"categories={_join(profile.categories)}; "
    f"bestFor={_join(profile.bestFor)}; "
    f"notBestFor={_join(profile.notBestFor)}; "
    f"routingKeywords={_join(profile.routingKeywords)}; "
    f"conversationStarters={_join(profile.conversationStarters)}; "
    f"retrieval_score={candidate.score}"
)
```

- [ ] **Step 6: Run router tests**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_router_service.py -q
```

Expected: PASS.

- [ ] **Step 7: Commit Task 2**

```bash
git add apps/api/app/advisor_router/profiles.py apps/api/app/advisor_router/retriever.py apps/api/app/advisor_router/llm_router.py apps/api/tests/test_advisor_router_service.py
git commit -m "feat: route with enhanced advisor profiles"
```

## Task 3: Frontend Creation And Build Detail Experience

**Files:**
- Modify: `apps/web/src/lib/api.ts`
- Modify: `apps/web/src/lib/api.test.ts`
- Modify: `apps/web/src/components/advisors/advisor-build-form.tsx`
- Modify: `apps/web/src/components/advisors/advisor-build-detail.tsx`
- Add: `apps/web/src/components/advisors/advisor-build-detail.test.tsx`

- [ ] **Step 1: Write failing API type test**

Modify the existing `creates and publishes advisor builds` test in `apps/web/src/lib/api.test.ts` so `createAdvisorBuild()` receives:

```ts
await expect(
  createAdvisorBuild({
    name: "Test Advisor",
    focus: "产品判断",
    best_for: ["产品取舍", "用户体验"],
    not_best_for: ["医疗诊断"],
    categories: ["产品"],
    reference_urls: ["https://example.com"],
  }),
).resolves.toMatchObject({
  id: "ab_123",
  slug: "test-advisor",
});
```

Add assertions:

```ts
expect(fetchMock).toHaveBeenNthCalledWith(
  1,
  expect.stringContaining("/api/advisor-builds"),
  expect.objectContaining({
    method: "POST",
    body: expect.stringContaining("best_for"),
  }),
);
expect(fetchMock).toHaveBeenNthCalledWith(
  1,
  expect.stringContaining("/api/advisor-builds"),
  expect.objectContaining({
    body: expect.stringContaining("not_best_for"),
  }),
);
```

- [ ] **Step 2: Run API test to verify it fails typecheck or assertion**

Run:

```bash
pnpm --filter web test -- src/lib/api.test.ts
```

Expected: FAIL because `AdvisorBuildCreatePayload` lacks the V1.1 hint fields.

- [ ] **Step 3: Extend frontend API types**

Modify `apps/web/src/lib/api.ts`:

```ts
export type EnhancedAdvisorProfile = {
  routerSummary?: string;
  expertise?: string[];
  exampleQuestions?: string[];
  categories?: string[];
  bestFor?: string[];
  notBestFor?: string[];
  routingKeywords?: string[];
  conversationStarters?: string[];
  qualityWarnings?: string[];
};

export type PersonaSummary = {
  name: string;
  slug: string;
  summary: string;
  profile?: EnhancedAdvisorProfile | null;
};

export type AdvisorBuildCreatePayload = {
  name: string;
  focus?: string;
  use_case?: string;
  notes?: string;
  best_for?: string[];
  not_best_for?: string[];
  categories?: string[];
  reference_urls?: string[];
};
```

Update `AdvisorBuildStatus.profile_preview` and validation:

```ts
profile_preview: EnhancedAdvisorProfile | null;
validation: {
  ok: boolean;
  errors: string[];
  warnings?: string[];
} | null;
```

- [ ] **Step 4: Update AdvisorBuildForm**

In `apps/web/src/components/advisors/advisor-build-form.tsx`, add helper:

```ts
function parseList(value: string) {
  return value
    .split(/[\n,，、]/)
    .map((item) => item.trim())
    .filter(Boolean);
}
```

Add state:

```ts
const [bestFor, setBestFor] = useState("");
const [notBestFor, setNotBestFor] = useState("");
const [categories, setCategories] = useState("");
```

Add payload fields in `createAdvisorBuild()`:

```ts
best_for: parseList(bestFor),
not_best_for: parseList(notBestFor),
categories: parseList(categories),
```

Add fields before reference URLs:

```tsx
<div className="advisor-build-grid">
  <div className="advisor-build-field">
    <label htmlFor="advisor-build-best-for">适合咨询的问题</label>
    <textarea
      id="advisor-build-best-for"
      onChange={(event) => setBestFor(event.target.value)}
      placeholder="例如：产品定位、增长策略、用户留存。可用逗号或换行分隔。"
      rows={3}
      value={bestFor}
    />
  </div>
  <div className="advisor-build-field">
    <label htmlFor="advisor-build-not-best-for">不适合处理的问题</label>
    <textarea
      id="advisor-build-not-best-for"
      onChange={(event) => setNotBestFor(event.target.value)}
      placeholder="例如：法律意见、医疗诊断、实时政策查询。"
      rows={3}
      value={notBestFor}
    />
  </div>
</div>

<div className="advisor-build-field">
  <label htmlFor="advisor-build-categories">分类或标签</label>
  <input
    id="advisor-build-categories"
    onChange={(event) => setCategories(event.target.value)}
    placeholder="例如：产品、增长、AI"
    type="text"
    value={categories}
  />
</div>
```

- [ ] **Step 5: Add AdvisorBuildDetail rendering test**

Create `apps/web/src/components/advisors/advisor-build-detail.test.tsx`:

```tsx
// @vitest-environment jsdom
import React from "react";
import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

vi.mock("../../lib/api", () => ({
  getAdvisorBuild: vi.fn().mockResolvedValue({
    id: "ab_123",
    status: "needs_review",
    name: "AI 增长顾问",
    slug: "ai-growth-advisor",
    current_step: "ready_for_review",
    error: null,
    artifact_preview: "# AI 增长顾问",
    profile_preview: {
      routerSummary: "适合 AI 产品增长。",
      categories: ["产品", "增长"],
      bestFor: ["AI 产品增长", "用户留存"],
      notBestFor: ["医疗诊断"],
      routingKeywords: ["AI 产品", "留存"],
      conversationStarters: ["我的 AI 产品留存低，该先改哪里？"],
      qualityWarnings: ["参考资料较少，画像更偏通用方法论。"],
    },
    sources: [],
    validation: {
      ok: true,
      errors: [],
      warnings: ["参考资料较少，画像更偏通用方法论。"],
    },
    events: [],
  }),
  publishAdvisorBuild: vi.fn(),
}));

import { AdvisorBuildDetail } from "./advisor-build-detail";

afterEach(() => {
  vi.clearAllMocks();
});

describe("AdvisorBuildDetail", () => {
  it("renders enhanced profile and quality warnings", async () => {
    render(<AdvisorBuildDetail buildId="ab_123" />);

    await waitFor(() => {
      expect(screen.getByText("AI 增长顾问")).toBeTruthy();
    });
    expect(screen.getByText("产品")).toBeTruthy();
    expect(screen.getByText("AI 产品增长")).toBeTruthy();
    expect(screen.getByText("医疗诊断")).toBeTruthy();
    expect(screen.getByText("AI 产品")).toBeTruthy();
    expect(screen.getByText("我的 AI 产品留存低，该先改哪里？")).toBeTruthy();
    expect(screen.getAllByText("参考资料较少，画像更偏通用方法论。").length).toBeGreaterThan(0);
  });
});
```

- [ ] **Step 6: Run detail test to verify it fails**

Run:

```bash
pnpm --filter web test -- src/components/advisors/advisor-build-detail.test.tsx
```

Expected: FAIL because the component does not display `bestFor`, `notBestFor`, `routingKeywords`, or warnings yet.

- [ ] **Step 7: Update AdvisorBuildDetail**

Modify `apps/web/src/components/advisors/advisor-build-detail.tsx`:

```ts
function profileList(profile: Record<string, unknown>, key: string) {
  const value = profile[key];
  return Array.isArray(value) ? value.map(String).filter(Boolean) : [];
}
```

Replace local list extraction with:

```ts
const categories = profileList(profile, "categories");
const expertise = profileList(profile, "expertise");
const bestFor = profileList(profile, "bestFor");
const notBestFor = profileList(profile, "notBestFor");
const routingKeywords = profileList(profile, "routingKeywords");
const questions = [
  ...profileList(profile, "conversationStarters"),
  ...profileList(profile, "exampleQuestions"),
].slice(0, 5);
const qualityWarnings = [
  ...profileList(profile, "qualityWarnings"),
  ...(build.validation?.warnings ?? []),
].filter((item, index, items) => items.indexOf(item) === index);
```

Inside the route profile panel, render sections:

```tsx
{categories.length ? (
  <div className="advisor-build-chip-row">
    {categories.map((item) => (
      <span key={`category-${item}`}>{item}</span>
    ))}
  </div>
) : null}

{bestFor.length ? (
  <div className="advisor-build-mini-section">
    <h4>适合咨询</h4>
    <ul>{bestFor.map((item) => <li key={item}>{item}</li>)}</ul>
  </div>
) : null}

{notBestFor.length ? (
  <div className="advisor-build-mini-section">
    <h4>不适合处理</h4>
    <ul>{notBestFor.map((item) => <li key={item}>{item}</li>)}</ul>
  </div>
) : null}

{routingKeywords.length ? (
  <div className="advisor-build-chip-row">
    {routingKeywords.map((item) => (
      <span key={`keyword-${item}`}>{item}</span>
    ))}
  </div>
) : null}
```

Before Skill preview, render warnings:

```tsx
{qualityWarnings.length ? (
  <article className="advisor-build-panel">
    <h3>质量提示</h3>
    <ul className="advisor-build-question-list">
      {qualityWarnings.map((item) => (
        <li key={item}>{item}</li>
      ))}
    </ul>
  </article>
) : null}
```

- [ ] **Step 8: Run frontend focused tests**

Run:

```bash
pnpm --filter web test -- src/lib/api.test.ts src/components/advisors/advisor-build-detail.test.tsx
```

Expected: PASS.

- [ ] **Step 9: Commit Task 3**

```bash
git add apps/web/src/lib/api.ts apps/web/src/lib/api.test.ts apps/web/src/components/advisors/advisor-build-form.tsx apps/web/src/components/advisors/advisor-build-detail.tsx apps/web/src/components/advisors/advisor-build-detail.test.tsx
git commit -m "feat: show advisor creation quality metadata"
```

## Task 4: Persona Detail And Discovery Use Enhanced Metadata

**Files:**
- Modify: `apps/web/src/app/personas/[slug]/page.tsx`
- Modify: `apps/web/src/app/personas/[slug]/page.test.tsx`
- Modify: `apps/web/src/lib/advisor-catalog.ts`
- Modify: `apps/web/src/app/advisors/page.test.tsx`

- [ ] **Step 1: Write failing persona detail test**

In `apps/web/src/app/personas/[slug]/page.test.tsx`, add a mock for `getPersonaBySlug` and a new test:

```tsx
import { vi } from "vitest";

vi.mock("../../../lib/api", async () => {
  const actual = await vi.importActual<typeof import("../../../lib/api")>("../../../lib/api");
  return {
    ...actual,
    getPersonaBySlug: vi.fn(async (slug: string) => {
      if (slug === "ai-growth-advisor") {
        return {
          name: "AI 增长顾问",
          slug,
          summary: "适合 AI 产品增长。",
          skill_name: "ai-growth-advisor-perspective",
          source_path: "examples/custom/ai-growth-advisor-perspective/SKILL.md",
          profile: {
            categories: ["产品", "增长"],
            bestFor: ["AI 产品增长", "用户留存"],
            notBestFor: ["医疗诊断"],
            conversationStarters: ["我的 AI 产品留存低，该先改哪里？"],
          },
        };
      }
      return actual.getPersonaBySlug(slug);
    }),
  };
});
```

Add test:

```tsx
it("renders enhanced custom advisor metadata", async () => {
  render(await PersonaDetailPage({ params: Promise.resolve({ slug: "ai-growth-advisor" }) }));

  expect(screen.getByText("产品")).toBeTruthy();
  expect(screen.getByText("AI 产品增长")).toBeTruthy();
  expect(screen.getByText("医疗诊断")).toBeTruthy();
  expect(screen.getByText("我的 AI 产品留存低，该先改哪里？")).toBeTruthy();
});
```

- [ ] **Step 2: Run persona detail test to verify it fails**

Run:

```bash
pnpm --filter web test -- 'src/app/personas/[slug]/page.test.tsx'
```

Expected: FAIL because persona detail page does not render enhanced profile fields.

- [ ] **Step 3: Update persona detail page**

Modify `apps/web/src/app/personas/[slug]/page.tsx`:

```tsx
function profileList(profile: Record<string, unknown> | null | undefined, key: string) {
  const value = profile?.[key];
  return Array.isArray(value) ? value.map(String).filter(Boolean) : [];
}
```

Inside the component:

```tsx
const categories = profileList(persona.profile, "categories");
const bestFor = profileList(persona.profile, "bestFor");
const notBestFor = profileList(persona.profile, "notBestFor");
const starters = profileList(persona.profile, "conversationStarters");
```

Render after intro:

```tsx
{categories.length ? (
  <div className="advisor-build-chip-row">
    {categories.map((item) => (
      <span key={item}>{item}</span>
    ))}
  </div>
) : null}

{starters.length ? (
  <div className="detail-block">
    <h2>可以这样开场</h2>
    <ul>
      {starters.map((item) => (
        <li key={item}>{item}</li>
      ))}
    </ul>
  </div>
) : (
  <div className="detail-block">
    <h2>适合这样开场</h2>
    <p>你可以先聊聊眼下最难决定的一件事、你已经试过的方法，以及你希望 TA 帮你看清什么。</p>
  </div>
)}

{bestFor.length ? (
  <div className="detail-block">
    <h2>适合咨询</h2>
    <ul>{bestFor.map((item) => <li key={item}>{item}</li>)}</ul>
  </div>
) : null}

{notBestFor.length ? (
  <div className="detail-block">
    <h2>不适合处理</h2>
    <ul>{notBestFor.map((item) => <li key={item}>{item}</li>)}</ul>
  </div>
) : null}
```

Remove the always-rendered static `适合这样开场` block to avoid duplicate headings when starters exist.

- [ ] **Step 4: Write failing advisor catalog test**

In `apps/web/src/app/advisors/page.test.tsx`, add a mocked persona:

```ts
{
  name: "AI 增长顾问",
  slug: "ai-growth-advisor",
  summary: "适合 AI 产品增长。",
  profile: {
    categories: ["增长"],
    conversationStarters: ["我的 AI 产品留存低，该先改哪里？"],
  },
},
```

Add assertion in the first test after rendering:

```ts
expect(screen.getByRole("link", { name: "查看顾问 AI 增长顾问" })).toBeTruthy();
```

- [ ] **Step 5: Update advisor catalog category fallback**

Modify `apps/web/src/lib/advisor-catalog.ts`:

```ts
const PROFILE_CATEGORY_TO_SLUG: Record<string, string> = {
  产品: "product-strategy",
  增长: "startup-growth",
  创业: "startup-growth",
  AI: "ai-engineering",
  工程: "ai-engineering",
  教育: "education-planning",
  升学: "education-planning",
  风险: "risk-decision",
  内容: "content-media",
  传播: "content-media",
  组织: "organization-management",
  管理: "organization-management",
};

function categorySlugFromProfile(persona: PersonaSummary) {
  const categories = Array.isArray(persona.profile?.categories)
    ? persona.profile.categories.map(String)
    : [];
  for (const category of categories) {
    const slug = PROFILE_CATEGORY_TO_SLUG[category];
    if (slug) {
      return slug;
    }
  }
  return "multi-angle";
}
```

Use it:

```ts
const categorySlug = copy?.categorySlug ?? categorySlugFromProfile(persona);
```

- [ ] **Step 6: Run focused frontend tests**

Run:

```bash
pnpm --filter web test -- 'src/app/personas/[slug]/page.test.tsx' src/app/advisors/page.test.tsx
```

Expected: PASS.

- [ ] **Step 7: Commit Task 4**

```bash
git add 'apps/web/src/app/personas/[slug]/page.tsx' 'apps/web/src/app/personas/[slug]/page.test.tsx' apps/web/src/lib/advisor-catalog.ts apps/web/src/app/advisors/page.test.tsx
git commit -m "feat: surface enhanced advisor metadata"
```

## Task 5: End-To-End Creation Loop Verification And Docs

**Files:**
- Modify: `apps/api/tests/test_advisor_builds_route.py`
- Modify: `docs/v1-runbook.md`

- [ ] **Step 1: Add backend end-to-end route smoke test**

Append to `apps/api/tests/test_advisor_builds_route.py`:

```python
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
```

- [ ] **Step 2: Run backend smoke test**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py::test_published_custom_advisor_can_be_routed_and_used -q
```

Expected: PASS.

- [ ] **Step 3: Update runbook**

In `docs/v1-runbook.md`, under `## 创建顾问`, add:

```markdown
### V1.1 创建闭环字段

创建顾问时可以选填：

- `best_for`：这位顾问最适合处理的问题。
- `not_best_for`：这位顾问不适合处理的问题，用于边界提示和路由降权。
- `categories`：顾问分类或标签，用于顾问发现页展示。

生成后的 `profile.json` 会额外包含：

- `categories`
- `bestFor`
- `notBestFor`
- `routingKeywords`
- `conversationStarters`
- `qualityWarnings`

`qualityWarnings` 是非阻断提示；只要 `validation.ok=true`，用户仍可发布。
```

Add smoke check:

```markdown
### 创建顾问闭环 smoke check

1. 设置 `ADVISOR_CREATION_ENABLED=true` 和 `LLM_PROVIDER=stub`。
2. 打开 `/advisors/new` 创建一个测试顾问。
3. 在 `/advisor-builds/<job_id>` 等待状态变为 `等待确认`。
4. 确认页面显示分类、适合咨询、不适合处理、推荐开场和质量提示。
5. 点击发布，确认跳转到 `/personas/<slug>`。
6. 打开 `/advisors`，确认新顾问可见。
7. 调用 `/api/router`，用相关问题确认新顾问能进入候选或成为主顾问。
8. 打开 `/chat?persona=<slug>`，确认能和新顾问单聊。
```

- [ ] **Step 4: Run full verification**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests -q
pnpm --filter web test
pnpm --filter web exec tsc --noEmit
pnpm --filter web build
pnpm --filter web exec playwright test
```

Expected: all PASS.

- [ ] **Step 5: Commit Task 5**

```bash
git add apps/api/tests/test_advisor_builds_route.py docs/v1-runbook.md
git commit -m "test: verify advisor creation loop"
```

## Self-Review

- Spec coverage: Task 1 covers enhanced `profile.json`, creation hints, quality warnings, and stub fallback. Task 2 covers router compatibility and enhanced metadata routing. Task 3 covers creation form and generation detail UX. Task 4 covers persona detail and discovery usage. Task 5 covers publish/readback/router/chat smoke checks and runbook updates.
- Placeholder scan: this plan does not use unresolved placeholder language or undefined implementation steps.
- Type consistency: backend request fields use snake_case (`best_for`, `not_best_for`, `categories`); persisted profile fields use camelCase where already established (`bestFor`, `notBestFor`, `routingKeywords`, `conversationStarters`, `qualityWarnings`); frontend API types mirror both contracts.
- Scope check: operations backlog features such as task list, retry, delete draft, versioning, and permissions are intentionally out of scope for V1.1.
