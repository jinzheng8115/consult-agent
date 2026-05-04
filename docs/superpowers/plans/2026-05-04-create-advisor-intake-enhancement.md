# Create Advisor Intake Enhancement Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade `/advisors/new` into a creation-only intake flow that supports both direct object creation and vague-need candidate recommendation, without changing the main consult/chat/router flows.

**Architecture:** Add a dedicated `advisor_create_intake` backend module in front of the existing `advisor_builds` workflow. The frontend `AdvisorBuildForm` becomes a small state machine (`idle -> analyzing -> candidate_choice -> draft_confirm`) that first calls the new intake API, then submits a normalized `AdvisorBuildCreatePayload` into the existing build pipeline.

**Tech Stack:** FastAPI, Pydantic, React, Next.js App Router, Vitest, pytest

---

## File Map

- Create: `apps/api/app/advisor_create_intake/__init__.py`
- Create: `apps/api/app/advisor_create_intake/schemas.py`
- Create: `apps/api/app/advisor_create_intake/templates.py`
- Create: `apps/api/app/advisor_create_intake/service.py`
- Create: `apps/api/app/advisor_create_intake/router.py`
- Create: `apps/api/tests/test_advisor_create_intake_service.py`
- Create: `apps/api/tests/test_advisor_create_intake_route.py`
- Modify: `apps/api/app/main.py`
- Modify: `apps/web/src/lib/api.ts`
- Modify: `apps/web/src/lib/api.test.ts`
- Modify: `apps/web/src/components/advisors/advisor-build-form.tsx`
- Modify: `apps/web/src/components/advisors/advisor-build-form.test.tsx`
- Modify: `apps/web/src/app/advisors/new/page.tsx`
- Modify: `docs/v1-runbook.md`

The new backend module owns only create-entry diagnosis and template recommendation. It must not import or mutate `advisor_router` or `chat` behavior. The frontend changes stay inside the create page and shared API client.

### Task 1: Add the backend intake contract and template library

**Files:**
- Create: `apps/api/app/advisor_create_intake/schemas.py`
- Create: `apps/api/app/advisor_create_intake/templates.py`
- Test: `apps/api/tests/test_advisor_create_intake_service.py`

- [ ] **Step 1: Write the failing schema and template tests**

```python
from app.advisor_create_intake.schemas import (
    AdvisorCreateIntakeRequest,
    AdvisorCreateIntakeResponse,
)
from app.advisor_create_intake.templates import CREATE_DIRECTION_TEMPLATES


def test_intake_request_trims_optional_fields():
    payload = AdvisorCreateIntakeRequest(
        query="  我想找一个更会做投资判断的人  ",
        useCase="  帮我复盘投资选择  ",
        notes="  希望更理性  ",
    )

    assert payload.query == "我想找一个更会做投资判断的人"
    assert payload.useCase == "帮我复盘投资选择"
    assert payload.notes == "希望更理性"


def test_create_direction_templates_cover_investment_need():
    investment = next(item for item in CREATE_DIRECTION_TEMPLATES if item.key == "investment-decision")

    assert investment.name == "投资决策复盘顾问"
    assert "投资" in investment.categories
    assert "投资复盘" in investment.bestFor


def test_candidate_choice_response_requires_prefill():
    payload = AdvisorCreateIntakeResponse.model_validate(
        {
            "mode": "candidate_choice",
            "normalizedNeed": "用户需要一个投资判断顾问方向。",
            "candidates": [
                {
                    "key": "investment-decision",
                    "name": "投资决策复盘顾问",
                    "candidateType": "advisor_direction",
                    "coreLens": "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
                    "whyFit": "用户更像在找一种判断框架。",
                    "limitations": "不提供实时荐股。",
                    "prefill": {
                        "name": "投资决策复盘顾问",
                        "focus": "投资判断与风险复盘",
                        "useCase": "帮助用户复盘投资选择、识别假设和风险",
                        "categories": ["投资", "决策"],
                        "bestFor": ["投资复盘"],
                        "notBestFor": ["实时荐股"],
                        "notes": "强调赔率与风险暴露。",
                    },
                }
            ],
        }
    )

    assert payload.mode == "candidate_choice"
    assert payload.candidates[0].prefill.name == "投资决策复盘顾问"
```

- [ ] **Step 2: Run the backend tests to verify they fail**

Run: `PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_create_intake_service.py -q`

Expected: FAIL with `ModuleNotFoundError: No module named 'app.advisor_create_intake'`

- [ ] **Step 3: Add the schemas and template library**

```python
# apps/api/app/advisor_create_intake/schemas.py
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


CandidateType = Literal["persona_direction", "theme_direction", "advisor_direction"]
IntakeMode = Literal["direct_build", "candidate_choice"]


def _strip(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


class AdvisorCreatePrefill(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    focus: str | None = Field(default=None, max_length=240)
    useCase: str | None = Field(default=None, max_length=240)
    categories: list[str] = Field(default_factory=list, max_length=5)
    bestFor: list[str] = Field(default_factory=list, max_length=8)
    notBestFor: list[str] = Field(default_factory=list, max_length=8)
    notes: str | None = Field(default=None, max_length=2000)


class AdvisorCreateCandidate(BaseModel):
    key: str
    name: str
    candidateType: CandidateType
    coreLens: str = Field(min_length=1)
    whyFit: str = Field(min_length=1)
    limitations: str = Field(min_length=1)
    prefill: AdvisorCreatePrefill


class AdvisorCreateIntakeRequest(BaseModel):
    query: str = Field(min_length=1, max_length=300)
    useCase: str | None = Field(default=None, max_length=240)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("query", "useCase", "notes", mode="before")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return _strip(value)


class AdvisorCreateIntakeResponse(BaseModel):
    mode: IntakeMode
    normalizedQuery: str | None = None
    normalizedNeed: str | None = None
    prefill: AdvisorCreatePrefill | None = None
    candidates: list[AdvisorCreateCandidate] = Field(default_factory=list)
```

```python
# apps/api/app/advisor_create_intake/templates.py
from __future__ import annotations

from pydantic import BaseModel, Field


class CreateDirectionTemplate(BaseModel):
    key: str
    name: str
    candidateType: str
    coreLens: str
    fitSignals: list[str] = Field(default_factory=list)
    focus: str
    useCase: str
    categories: list[str] = Field(default_factory=list)
    bestFor: list[str] = Field(default_factory=list)
    notBestFor: list[str] = Field(default_factory=list)
    notes: str | None = None


CREATE_DIRECTION_TEMPLATES = [
    CreateDirectionTemplate(
        key="investment-decision",
        name="投资决策复盘顾问",
        candidateType="advisor_direction",
        coreLens="把投资问题拆成假设、赔率、风险暴露和认知偏差。",
        fitSignals=["投资", "股票", "基金", "机会", "风险", "复盘"],
        focus="投资判断与风险复盘",
        useCase="帮助用户复盘投资选择、识别假设和风险",
        categories=["投资", "决策"],
        bestFor=["投资复盘", "风险判断", "认知偏差识别"],
        notBestFor=["实时荐股", "法律意见"],
        notes="强调赔率、假设验证和风险暴露。",
    ),
    CreateDirectionTemplate(
        key="anti-fragile-risk",
        name="反脆弱风险判断顾问",
        candidateType="advisor_direction",
        coreLens="围绕尾部风险、脆弱点和非对称收益来判断选择。",
        fitSignals=["风险", "黑天鹅", "不确定性", "脆弱", "尾部"],
        focus="风险管理与反脆弱判断",
        useCase="帮助用户评估不确定性和尾部风险",
        categories=["风险", "决策"],
        bestFor=["风险评估", "反脆弱策略", "尾部风险识别"],
        notBestFor=["确定性收益承诺"],
        notes="强调非对称收益与风险暴露。",
    ),
    CreateDirectionTemplate(
        key="content-growth-chinese",
        name="中文内容增长顾问",
        candidateType="advisor_direction",
        coreLens="把内容问题拆成定位、选题、传播和转化闭环。",
        fitSignals=["内容", "账号", "增长", "传播", "小红书", "视频"],
        focus="中文内容增长与传播",
        useCase="帮助用户优化账号定位、选题和增长动作",
        categories=["内容", "增长"],
        bestFor=["账号定位", "内容增长", "传播策略"],
        notBestFor=["平台违规申诉"],
        notes="强调定位、传播和转化闭环。",
    ),
]
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_create_intake_service.py -q`

Expected: PASS with `3 passed`

- [ ] **Step 5: Commit**

```bash
git add apps/api/app/advisor_create_intake/schemas.py \
  apps/api/app/advisor_create_intake/templates.py \
  apps/api/tests/test_advisor_create_intake_service.py
git commit -m "feat: add create intake schemas and templates"
```

### Task 2: Implement backend create-intake classification and route registration

**Files:**
- Create: `apps/api/app/advisor_create_intake/service.py`
- Create: `apps/api/app/advisor_create_intake/router.py`
- Create: `apps/api/app/advisor_create_intake/__init__.py`
- Create: `apps/api/tests/test_advisor_create_intake_route.py`
- Modify: `apps/api/app/main.py`
- Test: `apps/api/tests/test_advisor_create_intake_service.py`

- [ ] **Step 1: Add failing service and route tests**

```python
from fastapi.testclient import TestClient

from app.advisor_create_intake.service import create_intake
from app.main import create_app


def test_create_intake_returns_direct_build_for_named_person():
    result = create_intake({"query": "Jeff Cavaliere（油管健身博主）"})

    assert result.mode == "direct_build"
    assert result.prefill is not None
    assert result.prefill.name == "Jeff Cavaliere"


def test_create_intake_returns_candidate_choice_for_vague_need():
    result = create_intake({"query": "我想找一个更会做投资判断的人"})

    assert result.mode == "candidate_choice"
    assert len(result.candidates) >= 2
    assert all(candidate.prefill.name for candidate in result.candidates)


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
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_create_intake_service.py apps/api/tests/test_advisor_create_intake_route.py -q`

Expected: FAIL with missing `create_intake` or missing route registration

- [ ] **Step 3: Implement create-intake classification and the FastAPI route**

```python
# apps/api/app/advisor_create_intake/service.py
from __future__ import annotations

import re

from .schemas import (
    AdvisorCreateCandidate,
    AdvisorCreateIntakeRequest,
    AdvisorCreateIntakeResponse,
    AdvisorCreatePrefill,
)
from .templates import CREATE_DIRECTION_TEMPLATES


def _looks_like_named_target(query: str) -> bool:
    if "顾问" in query or "视角" in query:
        return True
    if "（" in query and "）" in query:
        return True
    if re.fullmatch(r"[\u4e00-\u9fff·]{2,8}", query):
        return True
    if re.fullmatch(r"[A-Za-z][A-Za-z .'-]{1,30}", query):
        return True
    return False


def _build_direct_prefill(query: str, use_case: str | None, notes: str | None) -> AdvisorCreatePrefill:
    normalized_name = query.split("（", 1)[0].split("(", 1)[0].strip()
    return AdvisorCreatePrefill(
        name=normalized_name or query,
        useCase=use_case,
        notes=notes,
    )


def _candidate_from_template(query: str, template) -> AdvisorCreateCandidate:
    return AdvisorCreateCandidate(
        key=template.key,
        name=template.name,
        candidateType=template.candidateType,
        coreLens=template.coreLens,
        whyFit=f"你的需求“{query}”与“{template.name}”的处理方式更接近。",
        limitations="这是待创建方向，不等于现成专家本人背书。",
        prefill=AdvisorCreatePrefill(
            name=template.name,
            focus=template.focus,
            useCase=template.useCase,
            categories=template.categories,
            bestFor=template.bestFor,
            notBestFor=template.notBestFor,
            notes=template.notes,
        ),
    )


def create_intake(payload: dict[str, object]) -> AdvisorCreateIntakeResponse:
    request = AdvisorCreateIntakeRequest.model_validate(payload)
    query = request.query
    if _looks_like_named_target(query):
        return AdvisorCreateIntakeResponse(
            mode="direct_build",
            normalizedQuery=query,
            prefill=_build_direct_prefill(query, request.useCase, request.notes),
        )

    scored = []
    lowered = query.lower()
    for template in CREATE_DIRECTION_TEMPLATES:
        score = sum(1 for signal in template.fitSignals if signal.lower() in lowered)
        if score > 0:
            scored.append((score, template))
    scored.sort(key=lambda item: (-item[0], item[1].key))
    selected = [template for _, template in scored[:3]] or CREATE_DIRECTION_TEMPLATES[:3]

    return AdvisorCreateIntakeResponse(
        mode="candidate_choice",
        normalizedNeed=f"用户需要一个更贴近“{query}”的新顾问方向。",
        candidates=[_candidate_from_template(query, template) for template in selected],
    )
```

```python
# apps/api/app/advisor_create_intake/router.py
from fastapi import APIRouter

from .schemas import AdvisorCreateIntakeRequest, AdvisorCreateIntakeResponse
from .service import create_intake

router = APIRouter(prefix="/api/advisor-create", tags=["advisor-create"])


@router.post("/intake", response_model=AdvisorCreateIntakeResponse)
def intake(request: AdvisorCreateIntakeRequest) -> AdvisorCreateIntakeResponse:
    return create_intake(request.model_dump())
```

```python
# apps/api/app/main.py
from app.advisor_create_intake.router import router as advisor_create_intake_router

# inside create_app()
app.include_router(advisor_create_intake_router)
```

- [ ] **Step 4: Run the service and route tests**

Run: `PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_create_intake_service.py apps/api/tests/test_advisor_create_intake_route.py -q`

Expected: PASS with `5 passed`

- [ ] **Step 5: Commit**

```bash
git add apps/api/app/advisor_create_intake \
  apps/api/app/main.py \
  apps/api/tests/test_advisor_create_intake_service.py \
  apps/api/tests/test_advisor_create_intake_route.py
git commit -m "feat: add create advisor intake API"
```

### Task 3: Add frontend API contract and create-page state machine

**Files:**
- Modify: `apps/web/src/lib/api.ts`
- Modify: `apps/web/src/lib/api.test.ts`
- Modify: `apps/web/src/components/advisors/advisor-build-form.tsx`
- Modify: `apps/web/src/components/advisors/advisor-build-form.test.tsx`
- Modify: `apps/web/src/app/advisors/new/page.tsx`

- [ ] **Step 1: Add failing frontend API and UI tests**

```tsx
it("requests create intake before creating a vague-need advisor", async () => {
  const fetchMock = vi.fn().mockResolvedValue({
    ok: true,
    json: vi.fn().mockResolvedValue({
      mode: "candidate_choice",
      normalizedNeed: "用户需要投资判断顾问方向。",
      candidates: [
        {
          key: "investment-decision",
          name: "投资决策复盘顾问",
          candidateType: "advisor_direction",
          coreLens: "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
          whyFit: "更像是在找一种判断框架。",
          limitations: "不提供实时荐股。",
          prefill: {
            name: "投资决策复盘顾问",
            focus: "投资判断与风险复盘",
            useCase: "帮助用户复盘投资选择、识别假设和风险",
            categories: ["投资", "决策"],
            bestFor: ["投资复盘"],
            notBestFor: ["实时荐股"],
            notes: "强调赔率与风险暴露。",
          },
        },
      ],
    }),
  })
  vi.stubGlobal("fetch", fetchMock)

  await expect(
    requestAdvisorCreateIntake({ query: "我想找一个更会做投资判断的人" }),
  ).resolves.toMatchObject({ mode: "candidate_choice" })
})
```

```tsx
it("shows candidate cards and creates from the selected direction", async () => {
  vi.mocked(requestAdvisorCreateIntake).mockResolvedValue({
    mode: "candidate_choice",
    normalizedNeed: "用户需要投资判断顾问方向。",
    candidates: [
      {
        key: "investment-decision",
        name: "投资决策复盘顾问",
        candidateType: "advisor_direction",
        coreLens: "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
        whyFit: "更像是在找一种判断框架。",
        limitations: "不提供实时荐股。",
        prefill: {
          name: "投资决策复盘顾问",
          focus: "投资判断与风险复盘",
          useCase: "帮助用户复盘投资选择、识别假设和风险",
          categories: ["投资", "决策"],
          bestFor: ["投资复盘"],
          notBestFor: ["实时荐股"],
          notes: "强调赔率与风险暴露。",
        },
      },
    ],
  })
  vi.mocked(createAdvisorBuild).mockResolvedValue({
    id: "ab_intake",
    status: "queued",
    slug: "investment-decision",
  })

  render(<AdvisorBuildForm onCreated={vi.fn()} />)
  fireEvent.change(screen.getByLabelText("想创建谁？"), {
    target: { value: "我想找一个更会做投资判断的人" },
  })
  fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }))

  await screen.findByRole("button", { name: "按这个方向创建" })
  fireEvent.click(screen.getByRole("button", { name: "按这个方向创建" }))
  fireEvent.click(screen.getByRole("button", { name: "开始生成顾问" }))

  await waitFor(() => {
    expect(createAdvisorBuild).toHaveBeenCalledWith(
      expect.objectContaining({
        name: "投资决策复盘顾问",
        focus: "投资判断与风险复盘",
      }),
    )
  })
})
```

- [ ] **Step 2: Run the frontend tests to verify they fail**

Run: `pnpm --filter web test -- --run src/lib/api.test.ts src/components/advisors/advisor-build-form.test.tsx`

Expected: FAIL with missing `requestAdvisorCreateIntake` export or missing candidate UI

- [ ] **Step 3: Add the frontend intake contract and the form state machine**

```ts
// apps/web/src/lib/api.ts
export type AdvisorCreateIntakePayload = {
  query: string;
  useCase?: string;
  notes?: string;
};

export type AdvisorCreatePrefill = {
  name: string;
  focus?: string;
  useCase?: string;
  categories?: string[];
  bestFor?: string[];
  notBestFor?: string[];
  notes?: string;
};

export type AdvisorCreateCandidate = {
  key: string;
  name: string;
  candidateType: "persona_direction" | "theme_direction" | "advisor_direction";
  coreLens: string;
  whyFit: string;
  limitations: string;
  prefill: AdvisorCreatePrefill;
};

export type AdvisorCreateIntakeResult =
  | {
      mode: "direct_build";
      normalizedQuery: string;
      prefill: AdvisorCreatePrefill;
      normalizedNeed?: null;
      candidates?: [];
    }
  | {
      mode: "candidate_choice";
      normalizedNeed: string;
      candidates: AdvisorCreateCandidate[];
      normalizedQuery?: null;
      prefill?: null;
    };

export async function requestAdvisorCreateIntake(
  payload: AdvisorCreateIntakePayload,
): Promise<AdvisorCreateIntakeResult> {
  const response = await fetch(`${getApiBaseUrl()}/api/advisor-create/intake`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    throw new Error(
      await readApiErrorMessage(response, `创建顾问入口判断失败：${response.status}`),
    );
  }

  return (await response.json()) as AdvisorCreateIntakeResult;
}
```

```tsx
// apps/web/src/components/advisors/advisor-build-form.tsx
type BuildFormView = "idle" | "analyzing" | "candidate_choice" | "draft_confirm";

const [view, setView] = useState<BuildFormView>("idle");
const [prefill, setPrefill] = useState<AdvisorCreatePrefill | null>(null);
const [candidates, setCandidates] = useState<AdvisorCreateCandidate[]>([]);

async function handleIntake(event: React.FormEvent<HTMLFormElement>) {
  event.preventDefault();
  const trimmedName = name.trim();
  if (!trimmedName) {
    setMessage("先输入你想创建的人物、主题或顾问能力。");
    return;
  }

  setView("analyzing");
  const result = await requestAdvisorCreateIntake({
    query: trimmedName,
    useCase: useCase.trim() || undefined,
    notes: notes.trim() || undefined,
  });

  if (result.mode === "direct_build") {
    setPrefill(result.prefill);
    setName(result.prefill.name);
    setFocus(result.prefill.focus ?? "");
    setUseCase(result.prefill.useCase ?? "");
    setCategories((result.prefill.categories ?? []).join("，"));
    setBestFor((result.prefill.bestFor ?? []).join("，"));
    setNotBestFor((result.prefill.notBestFor ?? []).join("，"));
    setNotes(result.prefill.notes ?? "");
    setView("draft_confirm");
    return;
  }

  setCandidates(result.candidates);
  setView("candidate_choice");
}

function applyCandidate(candidate: AdvisorCreateCandidate) {
  setPrefill(candidate.prefill);
  setName(candidate.prefill.name);
  setFocus(candidate.prefill.focus ?? "");
  setUseCase(candidate.prefill.useCase ?? "");
  setCategories((candidate.prefill.categories ?? []).join("，"));
  setBestFor((candidate.prefill.bestFor ?? []).join("，"));
  setNotBestFor((candidate.prefill.notBestFor ?? []).join("，"));
  setNotes(candidate.prefill.notes ?? "");
  setView("draft_confirm");
}
```

```tsx
// candidate_choice branch
{view === "candidate_choice" ? (
  <section aria-label="候选顾问方向">
    {candidates.map((candidate) => (
      <article key={candidate.key}>
        <h3>{candidate.name}</h3>
        <p>{candidate.coreLens}</p>
        <p>为什么适合：{candidate.whyFit}</p>
        <p>局限：{candidate.limitations}</p>
        <button type="button" onClick={() => applyCandidate(candidate)}>
          按这个方向创建
        </button>
      </article>
    ))}
    <button type="button" onClick={() => setView("idle")}>
      重新描述我的需求
    </button>
  </section>
) : null}
```

- [ ] **Step 4: Run the frontend tests to verify they pass**

Run: `pnpm --filter web test -- --run src/lib/api.test.ts src/components/advisors/advisor-build-form.test.tsx`

Expected: PASS with the new intake API coverage and create-form branch coverage

- [ ] **Step 5: Commit**

```bash
git add apps/web/src/lib/api.ts \
  apps/web/src/lib/api.test.ts \
  apps/web/src/components/advisors/advisor-build-form.tsx \
  apps/web/src/components/advisors/advisor-build-form.test.tsx \
  apps/web/src/app/advisors/new/page.tsx
git commit -m "feat: add create advisor intake flow"
```

### Task 4: Update page copy, run docs, and verify no main-flow regression

**Files:**
- Modify: `apps/web/src/app/advisors/new/page.tsx`
- Modify: `docs/v1-runbook.md`
- Test: `apps/api/tests/test_advisor_builds_route.py`
- Test: `apps/web/src/components/advisors/advisor-build-form.test.tsx`

- [ ] **Step 1: Add the page copy and runbook edits**

```tsx
// apps/web/src/app/advisors/new/page.tsx
<h1 className="page-hero-title advisor-page-title">
  <span className="page-hero-title-top">输入一句需求</span>
  <span className="page-hero-title-bottom">系统先判断，再帮你生成新顾问</span>
</h1>
<p className="page-hero-intro">
  支持两种方式：直接输入人物/主题，或先描述你想要什么样的顾问方向。
</p>
```

```md
<!-- docs/v1-runbook.md -->
## 创建顾问入口判断

- 页面入口：`/advisors/new`
- 新增接口：`POST /api/advisor-create/intake`
- 明确对象：直接进入创建草稿
- 模糊需求：返回 2-3 个新建顾问方向模板
- 创建链路不会推荐现有顾问聊天，也不会影响 `/api/router`
```

- [ ] **Step 2: Run focused regression tests**

Run: `PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_create_intake_service.py apps/api/tests/test_advisor_create_intake_route.py apps/api/tests/test_advisor_builds_route.py -q`

Expected: PASS with the new intake suite and existing build route coverage

Run: `pnpm --filter web test -- --run src/lib/api.test.ts src/components/advisors/advisor-build-form.test.tsx`

Expected: PASS

- [ ] **Step 3: Run final smoke checks**

Run: `pnpm --filter web exec tsc --noEmit`

Expected: PASS

Run: `PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_create_intake_service.py apps/api/tests/test_advisor_create_intake_route.py -q`

Expected: PASS

- [ ] **Step 4: Commit**

```bash
git add apps/web/src/app/advisors/new/page.tsx docs/v1-runbook.md
git commit -m "docs: document create advisor intake flow"
```

## Self-Review

- Spec coverage:
  - `/advisors/new` 单入口、双分流：Task 3
  - 模糊需求仅推荐新建方向模板：Task 1 + Task 2
  - 现有 `advisor_builds` 保持执行器角色：Task 2 + Task 3
  - 不改主咨询主链路：所有任务边界均排除 `advisor_router`、`chat`、`compare`
  - 文档更新：Task 4
- Placeholder scan:
  - No `TODO` / `TBD`
  - Every task includes exact files, code shape, commands, and expected outcomes
- Type consistency:
  - Backend uses `useCase` / `notBestFor` in intake response and maps to existing `use_case` / `not_best_for` only at the frontend submission boundary
  - Intake route path is consistently `POST /api/advisor-create/intake`

