# Advisor Lifecycle Enhancement Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade advisor creation into a full lifecycle flow with automatic public-figure web enrichment, clearer single-chat navigation, and published advisor management for quick edit, rebuild, and soft delete.

**Architecture:** Extend the existing `advisor_builds` runtime pipeline with a lightweight research stage that produces reusable research artifacts and explicit quality tiers before `profile.json` and `SKILL.md` generation. Persist lifecycle state in published advisor metadata, expose persona management APIs, and upgrade the H5 UI so advisor detail becomes the lifecycle hub while chat navigation becomes source-aware and history-safe.

**Tech Stack:** FastAPI, Pydantic, local runtime artifact store, Next.js App Router, React, Vitest, pytest

---

## File Map

### Backend files to modify

- `apps/api/app/advisor_builds/schemas.py`
  - Extend advisor build response types with research artifact summaries and quality metadata.
- `apps/api/app/advisor_builds/workflow.py`
  - Insert advisor classification and research steps before profile generation.
- `apps/api/app/advisor_builds/profile.py`
  - Merge structured research signals into normalized advisor profile output.
- `apps/api/app/advisor_builds/prompts.py`
  - Expand profile and skill prompts to consume research signals and quality tier.
- `apps/api/app/advisor_builds/publisher.py`
  - Publish research summary/signals alongside `SKILL.md` and `profile.json`.
- `apps/api/app/advisor_builds/service.py`
  - Support rebuild jobs from existing personas and hydrate richer build status data.
- `apps/api/app/personas/service.py`
  - Filter archived personas from active discovery while keeping archived lookup for history.
- `apps/api/app/personas/router.py`
  - Add `PATCH`, `DELETE`, and `POST /rebuild` persona lifecycle endpoints.

### Backend files to create

- `apps/api/app/advisor_builds/research.py`
  - Encapsulate automatic web enrichment: classify advisor type, fetch candidate sources, extract research signals, calculate quality tier.
- `apps/api/tests/test_persona_lifecycle_routes.py`
  - Cover quick edit, rebuild, soft delete, and archived persona lookup semantics.

### Backend files to test/extend

- `apps/api/tests/test_advisor_builds_route.py`
  - Add creation tests for automatic research artifacts and degraded basic draft states.
- `apps/api/tests/test_persona_routes.py`
  - Extend list/detail semantics around archived personas.

### Frontend files to modify

- `apps/web/src/lib/api.ts`
  - Add research metadata types plus persona quick edit, rebuild, and delete client methods.
- `apps/web/src/app/advisors/new/page.tsx`
  - Explain automatic public-figure enrichment in creation copy.
- `apps/web/src/components/advisors/advisor-build-detail.tsx`
  - Surface research source count, quality tier, and fallback/basic draft state.
- `apps/web/src/app/personas/[slug]/page.tsx`
  - Turn advisor detail into the main lifecycle hub with manage actions.
- `apps/web/src/app/chat/page.tsx`
  - Accept source-aware return context in search params.
- `apps/web/src/components/chat/chat-experience.tsx`
  - Render stable return links and source-aware chat navigation messaging.
- `apps/web/src/components/advisors/advisor-discovery.tsx`
  - Add light management affordance without turning the page into an admin table.
- `apps/web/src/lib/recent-sessions.ts`
  - Preserve archived advisor labels in history-safe links and session records.

### Frontend files to create

- `apps/web/src/components/advisors/advisor-manage-panel.tsx`
  - Shared quick edit / rebuild / delete action panel for persona detail.

### Frontend files to test/extend

- `apps/web/src/components/advisors/advisor-build-detail.test.tsx`
- `apps/web/src/app/personas/[slug]/page.test.tsx`
- `apps/web/src/app/chat/page.test.tsx`
- `apps/web/src/app/advisors/page.test.tsx`
- `apps/web/src/lib/api.test.ts`
- `apps/web/src/lib/recent-sessions.test.ts`

### Docs to update at the end

- `docs/v1-runbook.md`
  - Document automatic research, rebuild, and archive semantics.
- `README.md`
  - Reflect advisor lifecycle capabilities if the current root README exposes user-facing workflows.

## Task 1: Add backend research artifacts and quality metadata

**Files:**
- Create: `apps/api/app/advisor_builds/research.py`
- Modify: `apps/api/app/advisor_builds/schemas.py`
- Modify: `apps/api/app/advisor_builds/workflow.py`
- Test: `apps/api/tests/test_advisor_builds_route.py`

- [ ] **Step 1: Write the failing backend tests for automatic research artifacts**

```python
def test_public_figure_build_generates_research_artifacts(monkeypatch):
    monkeypatch.setenv("ADVISOR_CREATION_ENABLED", "true")
    monkeypatch.setenv("LLM_PROVIDER", "stub")

    response = client.post("/api/advisor-builds", json={"name": "段永平"})
    assert response.status_code == 200
    build_id = response.json()["id"]

    status = client.get(f"/api/advisor-builds/{build_id}").json()

    assert status["profile_preview"] is not None
    assert status["research_preview"]["qualityTier"] in {"strong", "medium", "weak"}
    assert isinstance(status["research_preview"]["sourceCount"], int)
    assert "research-summary.md" in status["research_preview"]["artifacts"]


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
        assert status.research_preview["mode"] == "custom_or_fictional"
    finally:
        _clean_build_artifacts(created.id, created.slug)
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py::test_public_figure_build_generates_research_artifacts -q
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py::test_custom_advisor_skips_public_web_enrichment -q
```

Expected: FAIL because `research_preview` and research artifacts do not exist yet.

- [ ] **Step 3: Implement research models and workflow hooks**

```python
# apps/api/app/advisor_builds/research.py
from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class ResearchResult:
    mode: str
    quality_tier: str
    sources: list[dict[str, str]]
    summary_markdown: str
    signals: dict[str, object]


def classify_advisor_request(request_payload: dict[str, object]) -> str:
    name = str(request_payload.get("name") or "").strip()
    if any("\u4e00" <= char <= "\u9fff" for char in name) and len(name) <= 8:
        return "public_figure"
    if name and any(token in name.lower() for token in ["advisor", "copilot", "framework"]):
        return "known_topic_or_brand"
    return "custom_or_fictional"
```

```python
# apps/api/app/advisor_builds/workflow.py
return [
    RuntimeStep(name="intake", handler=workflow.intake),
    RuntimeStep(name="advisor_classify", handler=workflow.advisor_classify),
    RuntimeStep(name="research_extract", handler=workflow.research_extract),
    RuntimeStep(name="profile_generate", handler=workflow.profile_generate),
    RuntimeStep(name="synthesize_skill", handler=workflow.synthesize_skill),
    RuntimeStep(name="validate", handler=workflow.validate),
]
```

```python
# apps/api/app/advisor_builds/schemas.py
class AdvisorBuildResearchPreview(BaseModel):
    mode: str
    qualityTier: Literal["strong", "medium", "weak"]
    sourceCount: int
    artifacts: list[str] = Field(default_factory=list)


class AdvisorBuildStatus(BaseModel):
    ...
    research_preview: AdvisorBuildResearchPreview | None = None
```

- [ ] **Step 4: Persist research artifacts with minimal stub implementation**

```python
def research_extract(self, context: RuntimeContext) -> None:
    mode = self.store.read_artifact_text(context.build_id, "advisor-mode.txt") or "custom_or_fictional"
    result = build_research_result(context.job.request, mode=mode)
    self.store.write_artifact_json(context.build_id, "research-sources.json", result.sources)
    self.store.write_artifact_text(context.build_id, "research-summary.md", result.summary_markdown)
    self.store.write_artifact_json(context.build_id, "research-signals.json", result.signals)
```

- [ ] **Step 5: Run the focused backend tests**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py::test_public_figure_build_generates_research_artifacts -q
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py::test_custom_advisor_skips_public_web_enrichment -q
```

Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add apps/api/app/advisor_builds/research.py apps/api/app/advisor_builds/schemas.py apps/api/app/advisor_builds/workflow.py apps/api/tests/test_advisor_builds_route.py
git commit -m "feat: add advisor research artifacts"
```

## Task 2: Feed research signals into profile and skill generation

**Files:**
- Modify: `apps/api/app/advisor_builds/profile.py`
- Modify: `apps/api/app/advisor_builds/prompts.py`
- Modify: `apps/api/app/advisor_builds/workflow.py`
- Test: `apps/api/tests/test_advisor_builds_route.py`

- [ ] **Step 1: Write failing tests for persona-specific enrichment**

```python
def test_research_signals_flow_into_profile_and_skill(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="段永平", use_case="投资与商业判断")
    )

    try:
        advisor_build_service.run_advisor_build(created.id)
        status = advisor_build_service.get_advisor_build(created.id)
        assert status is not None
        assert "不懂不做" in status.profile_preview["routingKeywords"]
        assert "长期" in status.artifact_preview
    finally:
        _clean_build_artifacts(created.id, created.slug)
```

- [ ] **Step 2: Run the failing test**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py::test_research_signals_flow_into_profile_and_skill -q
```

Expected: FAIL because research signals are not merged into profile or fallback skill yet.

- [ ] **Step 3: Merge research signals into normalized profile**

```python
def normalize_profile(
    payload: object,
    request_payload: dict[str, object],
    research_signals: dict[str, object] | None = None,
) -> dict[str, object]:
    fallback = fallback_profile(request_payload)
    signal_keywords = clean_string_list(
        (research_signals or {}).get("signatureBeliefs"),
        limit=6,
    )
    routing_keywords = merge_string_lists(
        signal_keywords,
        payload.get("routingKeywords") if isinstance(payload, dict) else [],
        fallback["routingKeywords"],
        limit=12,
    )
```

- [ ] **Step 4: Expand prompt inputs and fallback skill synthesis**

```python
result = create_llm_client(...).generate(
    build_skill_messages(
        slug=slug,
        request_payload=request_payload,
        research_summary=research_summary,
        research_signals=research_signals,
        profile=profile,
        template=template,
        extraction=extraction,
    )
)
```

```python
signature_beliefs = clean_string_list(research_signals.get("signatureBeliefs"), limit=3)
case_line = "、".join(clean_string_list(research_signals.get("notableCases"), limit=3))
```

- [ ] **Step 5: Run the focused test and full advisor build tests**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py::test_research_signals_flow_into_profile_and_skill -q
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py -q
```

Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add apps/api/app/advisor_builds/profile.py apps/api/app/advisor_builds/prompts.py apps/api/app/advisor_builds/workflow.py apps/api/tests/test_advisor_builds_route.py
git commit -m "feat: enrich advisor generation with research signals"
```

## Task 3: Publish lifecycle metadata and add persona quick edit / rebuild / soft delete APIs

**Files:**
- Modify: `apps/api/app/advisor_builds/publisher.py`
- Modify: `apps/api/app/advisor_builds/service.py`
- Modify: `apps/api/app/personas/service.py`
- Modify: `apps/api/app/personas/router.py`
- Create: `apps/api/tests/test_persona_lifecycle_routes.py`
- Test: `apps/api/tests/test_persona_routes.py`

- [ ] **Step 1: Write failing lifecycle route tests**

```python
def test_persona_quick_edit_updates_profile_summary(client):
    response = client.patch(
        "/api/personas/advisor-86496d4589",
        json={"summary": "更聚焦长期主义与商业判断。"},
    )
    assert response.status_code == 200
    assert response.json()["summary"] == "更聚焦长期主义与商业判断。"


def test_persona_rebuild_creates_new_build_job(client):
    response = client.post("/api/personas/advisor-86496d4589/rebuild")
    assert response.status_code == 200
    assert response.json()["status"] == "queued"


def test_persona_delete_archives_but_keeps_detail_lookup(client):
    response = client.delete("/api/personas/advisor-86496d4589")
    assert response.status_code == 200

    list_response = client.get("/api/personas")
    assert all(item["slug"] != "advisor-86496d4589" for item in list_response.json()["items"])

    detail_response = client.get("/api/personas/advisor-86496d4589")
    assert detail_response.status_code == 200
    assert detail_response.json()["profile"]["lifecycleState"] == "archived"
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_persona_lifecycle_routes.py -q
```

Expected: FAIL because these endpoints do not exist yet.

- [ ] **Step 3: Publish research artifacts and lifecycle metadata**

```python
# apps/api/app/advisor_builds/publisher.py
published_profile = {
    **profile_payload,
    "lifecycleState": "active",
    "archivedAt": None,
    "archivedReason": None,
}
```

```python
for artifact_name in ("research-summary.md", "research-signals.json"):
    source = build_dir / "artifacts" / artifact_name
    if source.exists():
        ...
```

- [ ] **Step 4: Add persona lifecycle service methods**

```python
def update_persona_metadata(slug: str, payload: dict[str, object]) -> PersonaDetail:
    ...


def rebuild_persona(slug: str) -> AdvisorBuildCreateResponse:
    ...


def archive_persona(slug: str) -> PersonaDetail:
    ...
```

- [ ] **Step 5: Expose lifecycle routes**

```python
@router.patch("/{slug}", response_model=PersonaDetail)
def patch_persona(slug: str, request: PersonaPatchRequest) -> PersonaDetail:
    ...


@router.post("/{slug}/rebuild", response_model=AdvisorBuildCreateResponse)
def rebuild_persona_detail(slug: str) -> AdvisorBuildCreateResponse:
    ...


@router.delete("/{slug}", response_model=PersonaDetail)
def delete_persona(slug: str) -> PersonaDetail:
    ...
```

- [ ] **Step 6: Run lifecycle and persona route tests**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_persona_lifecycle_routes.py -q
PYTHONPATH=apps/api pytest apps/api/tests/test_persona_routes.py -q
```

Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add apps/api/app/advisor_builds/publisher.py apps/api/app/advisor_builds/service.py apps/api/app/personas/service.py apps/api/app/personas/router.py apps/api/tests/test_persona_lifecycle_routes.py apps/api/tests/test_persona_routes.py
git commit -m "feat: add persona lifecycle management apis"
```

## Task 4: Extend frontend API client and build detail research visibility

**Files:**
- Modify: `apps/web/src/lib/api.ts`
- Modify: `apps/web/src/lib/api.test.ts`
- Modify: `apps/web/src/components/advisors/advisor-build-detail.tsx`
- Modify: `apps/web/src/components/advisors/advisor-build-detail.test.tsx`
- Modify: `apps/web/src/app/globals.css`

- [ ] **Step 1: Write failing frontend API and build detail tests**

```ts
it("parses research preview fields on advisor build status", async () => {
  global.fetch = vi.fn().mockResolvedValue(
    new Response(
      JSON.stringify({
        id: "ab_1",
        status: "needs_review",
        name: "段永平",
        slug: "duan-yongping",
        current_step: "ready_for_review",
        error: null,
        artifact_preview: "# 段永平",
        profile_preview: {},
        research_preview: {
          mode: "public_figure",
          qualityTier: "medium",
          sourceCount: 4,
          artifacts: ["research-summary.md", "research-signals.json"],
        },
        sources: [],
        validation: { ok: true, errors: [], warnings: [] },
        events: [],
      }),
    ),
  );

  const status = await getAdvisorBuild("ab_1");
  expect(status.research_preview?.qualityTier).toBe("medium");
});
```

```tsx
it("shows research quality tier and source count", async () => {
  vi.mocked(getAdvisorBuild).mockResolvedValue({
    ...build,
    research_preview: {
      mode: "public_figure",
      qualityTier: "medium",
      sourceCount: 4,
      artifacts: ["research-summary.md"],
    },
  });

  render(<AdvisorBuildDetail buildId="ab_1" />);
  expect(await screen.findByText("研究质量")).toBeTruthy();
  expect(screen.getByText("4 个来源")).toBeTruthy();
});
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
pnpm --filter web exec vitest run src/lib/api.test.ts src/components/advisors/advisor-build-detail.test.tsx
```

Expected: FAIL because `research_preview` is not typed or rendered.

- [ ] **Step 3: Add client types and lifecycle methods**

```ts
export type ResearchPreview = {
  mode: string;
  qualityTier: "strong" | "medium" | "weak";
  sourceCount: number;
  artifacts: string[];
};

export type PersonaPatchPayload = {
  name?: string;
  summary?: string;
  categories?: string[];
  bestFor?: string[];
  notBestFor?: string[];
  notes?: string;
};
```

```ts
export async function rebuildPersona(slug: string) {
  const response = await fetch(`${getApiBaseUrl()}/api/personas/${slug}/rebuild`, {
    method: "POST",
  });
  ...
}
```

- [ ] **Step 4: Render research quality and draft state on the build detail page**

```tsx
{build.research_preview ? (
  <div className="advisor-build-research-summary">
    <p className="eyebrow">研究质量</p>
    <strong>{QUALITY_LABELS[build.research_preview.qualityTier]}</strong>
    <p>{build.research_preview.sourceCount} 个来源</p>
  </div>
) : null}
```

- [ ] **Step 5: Run focused tests and a type check**

Run:

```bash
pnpm --filter web exec vitest run src/lib/api.test.ts src/components/advisors/advisor-build-detail.test.tsx
pnpm --filter web exec tsc --noEmit
```

Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add apps/web/src/lib/api.ts apps/web/src/lib/api.test.ts apps/web/src/components/advisors/advisor-build-detail.tsx apps/web/src/components/advisors/advisor-build-detail.test.tsx apps/web/src/app/globals.css
git commit -m "feat: show advisor research quality in build detail"
```

## Task 5: Turn advisor detail into the lifecycle hub

**Files:**
- Create: `apps/web/src/components/advisors/advisor-manage-panel.tsx`
- Modify: `apps/web/src/app/personas/[slug]/page.tsx`
- Modify: `apps/web/src/app/personas/[slug]/page.test.tsx`
- Modify: `apps/web/src/app/advisors/page.tsx`
- Modify: `apps/web/src/app/advisors/page.test.tsx`
- Modify: `apps/web/src/app/globals.css`

- [ ] **Step 1: Write failing UI tests for detail-page management actions**

```tsx
it("renders quick edit, rebuild, and delete actions on persona detail", async () => {
  render(await PersonaDetailPage({ params: Promise.resolve({ slug: "steve-jobs" }) }));
  expect(screen.getByRole("button", { name: "快速编辑" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "重新调研并重建" })).toBeTruthy();
  expect(screen.getByRole("button", { name: "删除顾问" })).toBeTruthy();
});
```

```tsx
it("shows manage entry on advisors list cards", async () => {
  render(await AdvisorsPage());
  expect(screen.getAllByText("管理")).not.toHaveLength(0);
});
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
pnpm --filter web exec vitest run src/app/personas/[slug]/page.test.tsx src/app/advisors/page.test.tsx
```

Expected: FAIL because management UI does not exist.

- [ ] **Step 3: Add shared manage panel and wire persona actions**

```tsx
export function AdvisorManagePanel({ slug, canArchive = true }: Props) {
  return (
    <div className="advisor-manage-panel">
      <button type="button">快速编辑</button>
      <button type="button">重新调研并重建</button>
      {canArchive ? <button type="button">删除顾问</button> : null}
    </div>
  );
}
```

- [ ] **Step 4: Add light management affordance in advisor list**

```tsx
<a className="advisor-card-manage-link" href={`/personas/${persona.slug}#manage`}>
  管理
</a>
```

- [ ] **Step 5: Run focused tests**

Run:

```bash
pnpm --filter web exec vitest run src/app/personas/[slug]/page.test.tsx src/app/advisors/page.test.tsx
```

Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add apps/web/src/components/advisors/advisor-manage-panel.tsx apps/web/src/app/personas/[slug]/page.tsx apps/web/src/app/personas/[slug]/page.test.tsx apps/web/src/app/advisors/page.tsx apps/web/src/app/advisors/page.test.tsx apps/web/src/app/globals.css
git commit -m "feat: add advisor lifecycle actions to detail views"
```

## Task 6: Make chat navigation source-aware and history-safe

**Files:**
- Modify: `apps/web/src/app/chat/page.tsx`
- Modify: `apps/web/src/components/chat/chat-experience.tsx`
- Modify: `apps/web/src/lib/recent-sessions.ts`
- Modify: `apps/web/src/app/chat/page.test.tsx`
- Modify: `apps/web/src/lib/recent-sessions.test.ts`
- Modify: `apps/web/src/app/globals.css`

- [ ] **Step 1: Write failing tests for source-aware return links and archived history labels**

```tsx
it("shows return to advisor detail when chat is opened from persona detail", async () => {
  render(
    await ChatPage({
      searchParams: Promise.resolve({
        persona: "steve-jobs",
        source: "persona-detail",
      }),
    }),
  );
  expect(screen.getByRole("link", { name: "返回顾问详情" })).toBeTruthy();
});
```

```ts
it("preserves archived advisor labels in recent sessions", () => {
  const href = buildHistoryHref({
    id: "sess_1",
    personaSlug: "archived-advisor",
    personaName: "已删除顾问（原：段永平）",
  });
  expect(href).toContain("history=sess_1");
});
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
pnpm --filter web exec vitest run src/app/chat/page.test.tsx src/lib/recent-sessions.test.ts
```

Expected: FAIL because chat source semantics and archived labels are not implemented.

- [ ] **Step 3: Add source-aware search params and header actions**

```tsx
type ChatPageProps = {
  searchParams?: Promise<{
    persona?: string;
    q?: string;
    history?: string;
    compareHistory?: string;
    source?: "home" | "persona-detail" | "compare";
  }>;
};
```

```tsx
{entrySource === "persona-detail" ? (
  <a href={`/personas/${personaSlug}`}>返回顾问详情</a>
) : null}
{entrySource === "compare" ? <a href="/compare">返回多顾问咨询</a> : null}
```

- [ ] **Step 4: Preserve archived display names in stored session snapshots**

```ts
export type StoredSessionPersona = {
  personaSlug?: string;
  personaName?: string;
  lifecycleState?: "active" | "archived";
};
```

- [ ] **Step 5: Run focused tests and full chat-related tests**

Run:

```bash
pnpm --filter web exec vitest run src/app/chat/page.test.tsx src/lib/recent-sessions.test.ts
pnpm --filter web exec vitest run src/components/history/history-list.test.tsx src/components/home/recent-sessions-live.test.tsx
```

Expected: PASS

- [ ] **Step 6: Commit**

```bash
git add apps/web/src/app/chat/page.tsx apps/web/src/components/chat/chat-experience.tsx apps/web/src/lib/recent-sessions.ts apps/web/src/app/chat/page.test.tsx apps/web/src/lib/recent-sessions.test.ts apps/web/src/app/globals.css
git commit -m "feat: improve source-aware chat navigation"
```

## Task 7: Final integration, docs, and regression sweep

**Files:**
- Modify: `docs/v1-runbook.md`
- Modify: `README.md`
- Test: `apps/api/tests/test_advisor_builds_route.py`
- Test: `apps/api/tests/test_persona_lifecycle_routes.py`
- Test: `apps/web/src/app/personas/[slug]/page.test.tsx`
- Test: `apps/web/src/app/chat/page.test.tsx`

- [ ] **Step 1: Update runbook and user-facing docs**

```md
## Advisor Lifecycle

- Creating a public-figure advisor from name only now triggers automatic web enrichment.
- Published advisors support quick edit, rebuild, and archive.
- Archived advisors disappear from active discovery but remain readable in history.
```

- [ ] **Step 2: Run backend regression suite**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests -q
```

Expected: PASS

- [ ] **Step 3: Run frontend regression suite**

Run:

```bash
pnpm --filter web test
pnpm --filter web exec tsc --noEmit
pnpm --filter web build
```

Expected: PASS

- [ ] **Step 4: Run smoke flow manually**

Run:

```bash
pnpm dev
```

Expected smoke checks:

- create `段永平` using name only
- verify build detail shows research quality and source count
- publish advisor
- open advisor detail and see manage actions
- rebuild advisor and confirm new preview job appears
- archive advisor and confirm history still opens
- enter chat from advisor detail and see `返回顾问详情`

- [ ] **Step 5: Commit**

```bash
git add docs/v1-runbook.md README.md
git commit -m "docs: update advisor lifecycle runbook"
```

## Self-Review

### Spec coverage

- Automatic public-figure enrichment: covered by Tasks 1 and 2.
- Research artifacts, quality tiers, degraded basic drafts: covered by Tasks 1, 2, and 4.
- Advisor detail as lifecycle hub: covered by Task 5.
- Quick edit / rebuild / soft delete APIs: covered by Task 3.
- Chat navigation closure and homepage history safety: covered by Task 6.
- Runbook and regression verification: covered by Task 7.

### Placeholder scan

- No `TODO`, `TBD`, or “implement later” markers remain.
- Each task includes concrete files, commands, and expected outcomes.

### Type consistency

- `research_preview`, `qualityTier`, `lifecycleState`, and rebuild route names are used consistently across backend and frontend tasks.
- Archive semantics are consistently `active | archived`.
