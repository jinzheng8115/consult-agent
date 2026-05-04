# Advisor Create Type Split Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Split advisor creation into explicit `persona` and `direction` flows, then upgrade direction candidate generation so investment-like inputs no longer collapse to the same two template cards.

**Architecture:** Keep `POST /api/advisor-create/intake` as the single backend entry, but extend its request contract with `creationType` and branch inside the intake service. The `persona` branch performs only lightweight normalization and returns `direct_build`, while the `direction` branch uses an LLM-first candidate generator plus query-aware template fallback to return `1 primary + 2 alternatives`. The frontend create page becomes a small state machine with an explicit type-selection layer before entering either flow.

**Tech Stack:** FastAPI, Pydantic, Python LLM helpers, React, Next.js App Router, Vitest, pytest

---

## File Map

- Modify: `apps/api/app/advisor_create_intake/schemas.py`
- Modify: `apps/api/app/advisor_create_intake/service.py`
- Modify: `apps/api/app/advisor_create_intake/templates.py`
- Modify: `apps/api/app/llm/service.py`
- Modify: `apps/api/tests/test_advisor_create_intake_service.py`
- Modify: `apps/api/tests/test_advisor_create_intake_route.py`
- Modify: `apps/api/tests/test_llm_service.py`
- Modify: `apps/web/src/lib/api.ts`
- Modify: `apps/web/src/lib/api.test.ts`
- Modify: `apps/web/src/components/advisors/advisor-build-form.tsx`
- Modify: `apps/web/src/components/advisors/advisor-build-form.test.tsx`
- Modify: `apps/web/src/app/globals.css`
- Modify: `docs/v1-runbook.md`

The backend work stays fully inside the advisor-creation intake module plus its LLM helper. The frontend work stays inside the create page API types, form state machine, and CSS. No homepage consult flow, router, chat, compare, or advisor build workflow files should change in this plan.

### Task 1: Extend the intake contract for explicit creation types and ranked candidates

**Files:**
- Modify: `apps/api/app/advisor_create_intake/schemas.py`
- Modify: `apps/web/src/lib/api.ts`
- Modify: `apps/api/tests/test_advisor_create_intake_route.py`
- Modify: `apps/web/src/lib/api.test.ts`

- [ ] **Step 1: Write the failing contract tests first**

```python
# apps/api/tests/test_advisor_create_intake_route.py
def test_create_intake_route_accepts_creation_type_for_persona():
    client = TestClient(create_app())

    response = client.post(
        "/api/advisor-create/intake",
        json={
            "creationType": "persona",
            "query": "Jeff Cavaliere（健身博主）",
            "useCase": "帮我拆训练计划",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "direct_build"
    assert payload["prefill"]["name"] == "Jeff Cavaliere"


def test_create_intake_route_accepts_creation_type_for_direction_candidates():
    client = TestClient(create_app())

    response = client.post(
        "/api/advisor-create/intake",
        json={
            "creationType": "direction",
            "query": "我想做一个帮助我复盘美股交易的顾问",
            "useCase": "重点复盘追高和仓位失控",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["mode"] == "candidate_choice"
    assert payload["candidates"][0]["candidateRank"] == "primary"
    assert payload["candidates"][1]["candidateRank"] == "alternative"
```

```ts
// apps/web/src/lib/api.test.ts
it("posts creationType in advisor create intake requests", async () => {
  global.fetch = vi.fn().mockResolvedValue({
    ok: true,
    json: async () => ({
      mode: "direct_build",
      normalizedQuery: "段永平",
      prefill: { name: "段永平" },
    }),
  } as Response);

  await requestAdvisorCreateIntake({
    creationType: "persona",
    query: "段永平",
  });

  expect(global.fetch).toHaveBeenCalledWith(
    `${getApiBaseUrl()}/api/advisor-create/intake`,
    expect.objectContaining({
      body: JSON.stringify({
        creationType: "persona",
        query: "段永平",
      }),
    }),
  );
});

it("parses ranked create-intake candidates", async () => {
  global.fetch = vi.fn().mockResolvedValue({
    ok: true,
    json: async () => ({
      mode: "candidate_choice",
      normalizedNeed: "用户需要一个更偏交易纪律的投资顾问。",
      candidates: [
        {
          key: "discipline",
          name: "交易纪律复盘顾问",
          candidateType: "advisor_direction",
          candidateRank: "primary",
          generationSource: "llm",
          coreLens: "先复盘动作，再校准纪律。",
          whyFit: "最贴近追高交易纠偏。",
          limitations: "不提供实时荐股。",
          prefill: { name: "交易纪律复盘顾问" },
        },
      ],
    }),
  } as Response);

  await expect(
    requestAdvisorCreateIntake({
      creationType: "direction",
      query: "帮我复盘追高买入",
    }),
  ).resolves.toMatchObject({
    mode: "candidate_choice",
    candidates: [expect.objectContaining({ candidateRank: "primary" })],
  });
});
```

- [ ] **Step 2: Run the contract tests to verify they fail**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_create_intake_route.py -q
pnpm --filter web test -- --run src/lib/api.test.ts
```

Expected:

- Backend route test fails because `creationType`, `candidateRank`, and `generationSource` are not part of the current schemas.
- Frontend API test fails because `AdvisorCreateIntakePayload` does not yet include `creationType`.

- [ ] **Step 3: Extend the request and candidate schemas on both backend and frontend**

```python
# apps/api/app/advisor_create_intake/schemas.py
CreationType = Literal["persona", "direction"]
CandidateRank = Literal["primary", "alternative"]
GenerationSource = Literal["llm", "template_fallback"]


class AdvisorCreateCandidate(BaseModel):
    key: str
    name: str
    candidateType: CandidateType
    candidateRank: CandidateRank = "alternative"
    generationSource: GenerationSource = "template_fallback"
    coreLens: str = Field(min_length=1)
    whyFit: str = Field(min_length=1)
    limitations: str = Field(min_length=1)
    prefill: AdvisorCreatePrefill


class AdvisorCreateIntakeRequest(BaseModel):
    creationType: CreationType
    query: str = Field(min_length=1, max_length=300)
    useCase: str | None = Field(default=None, max_length=240)
    notes: str | None = Field(default=None, max_length=2000)
```

```ts
// apps/web/src/lib/api.ts
export type AdvisorCreateIntakePayload = {
  creationType: "persona" | "direction";
  query: string;
  useCase?: string;
  notes?: string;
};

export type AdvisorCreateCandidate = {
  key: string;
  name: string;
  candidateType: "persona_direction" | "theme_direction" | "advisor_direction";
  candidateRank: "primary" | "alternative";
  generationSource: "llm" | "template_fallback";
  coreLens: string;
  whyFit: string;
  limitations: string;
  prefill: AdvisorCreatePrefill;
};
```

- [ ] **Step 4: Re-run the contract tests until they pass**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_create_intake_route.py -q
pnpm --filter web test -- --run src/lib/api.test.ts
```

Expected:

- Route tests pass with the new request and response contract.
- API tests pass and confirm `creationType` is posted and candidate metadata is parsed.

- [ ] **Step 5: Commit the contract change**

```bash
git add apps/api/app/advisor_create_intake/schemas.py apps/web/src/lib/api.ts apps/api/tests/test_advisor_create_intake_route.py apps/web/src/lib/api.test.ts
git commit -m "feat: add advisor create type-split intake contract"
```

### Task 2: Split the backend intake service into explicit persona and direction branches

**Files:**
- Modify: `apps/api/app/advisor_create_intake/service.py`
- Modify: `apps/api/tests/test_advisor_create_intake_service.py`

- [ ] **Step 1: Write failing tests for explicit branching**

```python
# apps/api/tests/test_advisor_create_intake_service.py
def test_create_intake_persona_branch_does_not_enter_candidate_flow(monkeypatch):
    calls = {"llm": 0}

    monkeypatch.setattr(
        "app.advisor_create_intake.service.generate_create_intake_candidates",
        lambda **kwargs: calls.__setitem__("llm", calls["llm"] + 1),
    )

    result = create_intake(
        {
          "creationType": "persona",
          "query": "Jeff Cavaliere（健身博主）",
          "useCase": "帮我拆训练动作",
        }
    )

    assert result.mode == "direct_build"
    assert result.prefill is not None
    assert result.prefill.name == "Jeff Cavaliere"
    assert calls["llm"] == 0


def test_create_intake_direction_branch_skips_person_name_guessing(monkeypatch):
    monkeypatch.setattr(
        "app.advisor_create_intake.service.generate_create_intake_candidates",
        lambda **kwargs: {
            "normalizedNeed": "用户需要一个帮他复盘美股交易纪律的新顾问。",
            "candidates": [
                AdvisorCreateCandidate(
                    key="trade-discipline",
                    name="美股交易纪律复盘顾问",
                    candidateType="advisor_direction",
                    candidateRank="primary",
                    generationSource="llm",
                    coreLens="围绕追高、止损、仓位和复盘纪律拆问题。",
                    whyFit="输入描述的是顾问能力，不是具体人物。",
                    limitations="不提供实时个股建议。",
                    prefill=AdvisorCreatePrefill(name="美股交易纪律复盘顾问"),
                ),
                AdvisorCreateCandidate(
                    key="risk-exposure",
                    name="仓位与风险暴露判断顾问",
                    candidateType="advisor_direction",
                    candidateRank="alternative",
                    generationSource="llm",
                    coreLens="聚焦仓位、波动承受和风险暴露。",
                    whyFit="适合作为备选风险视角。",
                    limitations="不替代财务顾问。",
                    prefill=AdvisorCreatePrefill(name="仓位与风险暴露判断顾问"),
                ),
            ],
        },
    )

    result = create_intake(
        {
          "creationType": "direction",
          "query": "Jeff 投资专家",
          "useCase": "其实我想创建一种投资判断顾问能力，不是某个人",
        }
    )

    assert result.mode == "candidate_choice"
    assert result.candidates[0].name == "美股交易纪律复盘顾问"
```

- [ ] **Step 2: Run the intake service tests to verify current branching fails**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_create_intake_service.py -q
```

Expected:

- FAIL because `create_intake()` currently has no `creationType` branch and still routes everything through `_looks_like_named_target()`.

- [ ] **Step 3: Refactor intake branching to dispatch by explicit creation type**

```python
# apps/api/app/advisor_create_intake/service.py
def create_intake(payload: dict[str, object]) -> AdvisorCreateIntakeResponse:
    request = AdvisorCreateIntakeRequest.model_validate(payload)

    if request.creationType == "persona":
        return AdvisorCreateIntakeResponse(
            mode="direct_build",
            normalizedQuery=request.query,
            prefill=_build_persona_prefill(
                query=request.query,
                use_case=request.useCase,
                notes=request.notes,
            ),
        )

    llm_payload = generate_create_intake_candidates(
        creation_type="direction",
        query=request.query,
        use_case=request.useCase,
        notes=request.notes,
        template_hints=CREATE_DIRECTION_TEMPLATES,
    )
    if llm_payload is not None:
        return AdvisorCreateIntakeResponse.model_validate(
            {
                "mode": "candidate_choice",
                "normalizedNeed": llm_payload["normalizedNeed"],
                "candidates": llm_payload["candidates"],
            }
        )

    return AdvisorCreateIntakeResponse(
        mode="candidate_choice",
        normalizedNeed=f"用户需要一个更贴近“{request.query}”的新顾问方向。",
        candidates=_select_template_candidates(
            query=request.query,
            use_case=request.useCase,
            notes=request.notes,
        ),
    )


def _build_persona_prefill(
    query: str,
    use_case: str | None,
    notes: str | None,
) -> AdvisorCreatePrefill:
    normalized_name = query.split("（", 1)[0].split("(", 1)[0].strip()
    return AdvisorCreatePrefill(
        name=normalized_name or query.strip(),
        useCase=use_case,
        notes=notes,
    )
```

- [ ] **Step 4: Run the branch tests and existing intake tests again**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_create_intake_service.py -q
```

Expected:

- Persona-branch tests pass without candidate generation.
- Direction-branch tests pass and no longer depend on person-name heuristics.

- [ ] **Step 5: Commit the backend branch split**

```bash
git add apps/api/app/advisor_create_intake/service.py apps/api/tests/test_advisor_create_intake_service.py
git commit -m "feat: split advisor create intake by creation type"
```

### Task 3: Upgrade direction candidate generation to LLM-first plus query-aware fallback

**Files:**
- Modify: `apps/api/app/advisor_create_intake/templates.py`
- Modify: `apps/api/app/advisor_create_intake/service.py`
- Modify: `apps/api/app/llm/service.py`
- Modify: `apps/api/tests/test_llm_service.py`
- Modify: `apps/api/tests/test_advisor_create_intake_service.py`

- [ ] **Step 1: Write failing tests for ranked LLM candidates and query-aware fallback names**

```python
# apps/api/tests/test_llm_service.py
def test_build_create_intake_messages_include_direction_ranking_rules():
    messages = build_create_intake_messages(
        creation_type="direction",
        query="我总是在加密货币里追涨杀跌，想做一个顾问帮我纠偏",
        use_case="更想先管住仓位和动作纪律",
        notes="不要输出固定模板名字",
        template_hints=[
            {
                "key": "trade-discipline",
                "name": "交易纪律与执行复盘",
                "focus": "交易纪律与动作复盘",
                "bestFor": ["追涨杀跌纠偏"],
                "notBestFor": ["实时荐股"],
            }
        ],
    )

    assert "primary" in messages[0]["content"]
    assert "alternative" in messages[0]["content"]
    assert "不要输出固定模板名字" in messages[0]["content"]
    assert "交易纪律与执行复盘" in messages[0]["content"]
```

```python
# apps/api/tests/test_advisor_create_intake_service.py
def test_direction_fallback_renames_candidates_from_query(monkeypatch):
    monkeypatch.setattr(
        "app.advisor_create_intake.service.generate_create_intake_candidates",
        lambda **kwargs: None,
    )

    result = create_intake(
        {
            "creationType": "direction",
            "query": "我总是在加密货币里追涨杀跌，想做一个顾问帮我纠偏",
            "useCase": "重点控制仓位和止损纪律",
        }
    )

    assert result.mode == "candidate_choice"
    assert result.candidates[0].candidateRank == "primary"
    assert result.candidates[0].generationSource == "template_fallback"
    assert result.candidates[0].name in {
        "短线交易纪律复盘顾问",
        "追涨杀跌风险控制顾问",
    }
    assert len(result.candidates) == 3
```

- [ ] **Step 2: Run the LLM and intake tests to verify current naming and ranking are insufficient**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_llm_service.py apps/api/tests/test_advisor_create_intake_service.py -q
```

Expected:

- FAIL because the current LLM prompt does not mention explicit ranking and the template fallback still emits fixed names from a tiny catalog.

- [ ] **Step 3: Expand the direction skeleton catalog and add ranked fallback generation**

```python
# apps/api/app/advisor_create_intake/templates.py
CREATE_DIRECTION_TEMPLATES = [
    CreateDirectionTemplate(
        key="trade-discipline",
        name="交易纪律与执行复盘",
        candidateType="advisor_direction",
        coreLens="围绕动作纪律、追高止损和执行复盘来纠偏。",
        fitSignals=["追涨", "杀跌", "短线", "纪律", "止损", "仓位"],
        focus="交易纪律与执行复盘",
        useCase="帮助用户复盘交易动作并校准纪律",
        categories=["投资", "交易", "纪律"],
        bestFor=["追涨杀跌纠偏", "交易动作复盘"],
        notBestFor=["实时荐股"],
        notes="强调动作纪律、止损规则和仓位控制。",
    ),
    CreateDirectionTemplate(
        key="risk-exposure",
        name="风险暴露与仓位控制",
        candidateType="advisor_direction",
        coreLens="围绕波动承受能力、仓位结构和风险暴露做判断。",
        fitSignals=["仓位", "风险", "波动", "暴露", "回撤"],
        focus="风险暴露与仓位控制",
        useCase="帮助用户识别过量暴露和仓位失衡",
        categories=["投资", "风险"],
        bestFor=["仓位控制", "回撤管理"],
        notBestFor=["收益承诺"],
        notes="强调仓位结构和回撤容忍度。",
    ),
]
```

```python
# apps/api/app/advisor_create_intake/service.py
def _select_template_candidates(
    query: str,
    use_case: str | None,
    notes: str | None,
) -> list[AdvisorCreateCandidate]:
    selected = _select_direction_skeletons(query)
    normalized_query = _compact_query_context(query, use_case, notes)
    candidates: list[AdvisorCreateCandidate] = []
    for index, template in enumerate(selected[:3]):
        display_name = _render_fallback_candidate_name(template, normalized_query)
        candidates.append(
            AdvisorCreateCandidate(
                key=template.key,
                name=display_name,
                candidateType=template.candidateType,
                candidateRank="primary" if index == 0 else "alternative",
                generationSource="template_fallback",
                coreLens=template.coreLens,
                whyFit=_build_template_why_fit(template, normalized_query),
                limitations="这是基于你的需求生成的新顾问方向，不等于现成专家本人背书。",
                prefill=AdvisorCreatePrefill(
                    name=display_name,
                    focus=template.focus,
                    useCase=template.useCase,
                    categories=template.categories,
                    bestFor=template.bestFor,
                    notBestFor=template.notBestFor,
                    notes=template.notes,
                ),
            )
        )
    return candidates
```

- [ ] **Step 4: Update the LLM prompt and parser to return ranked direction candidates**

```python
# apps/api/app/llm/service.py
def build_create_intake_messages(
    *,
    creation_type: str,
    query: str,
    use_case: str | None,
    notes: str | None,
    template_hints: list[object],
) -> list[ChatMessage]:
    system_prompt = "\n".join(
        [
            "You generate candidate advisor directions for a Chinese advisor creation intake flow.",
            "This request is already confirmed as a direction-creation request, not a real person lookup.",
            "Return strict JSON only.",
            'JSON schema: {"normalizedNeed":"...","candidates":[{"key":"...","name":"...","candidateType":"advisor_direction","candidateRank":"primary|alternative","generationSource":"llm","coreLens":"...","whyFit":"...","limitations":"...","prefill":{"name":"...","focus":"...","useCase":"...","categories":["..."],"bestFor":["..."],"notBestFor":["..."],"notes":"..."}}]}',
            "Return exactly 3 candidates: 1 primary and 2 alternative.",
            "Do not repeat the same fixed template names unless the user query naturally demands them.",
            "Use the user's use case and notes as actual ranking signals.",
        ]
    )
```

```python
# apps/api/app/llm/service.py
def generate_create_intake_candidates(
    *,
    creation_type: str,
    query: str,
    use_case: str | None,
    notes: str | None,
    template_hints: list[object],
) -> dict[str, object] | None:
    if creation_type != "direction":
        return None
    provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()
    if provider == "stub":
        return None
    client = create_llm_client(model_override=get_setting("ADVISOR_CREATE_INTAKE_MODEL") or None)
    result = client.generate(
        build_create_intake_messages(
            creation_type=creation_type,
            query=query,
            use_case=use_case,
            notes=notes,
            template_hints=template_hints,
        )
    )
    return parse_create_intake_candidates(result.answer)
```

- [ ] **Step 5: Run the focused backend tests and commit**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_llm_service.py apps/api/tests/test_advisor_create_intake_service.py apps/api/tests/test_advisor_create_intake_route.py -q
```

Expected:

- LLM prompt tests pass with explicit ranking instructions.
- Template fallback tests pass with query-aware names instead of the same two static investment cards.

Commit:

```bash
git add apps/api/app/advisor_create_intake/templates.py apps/api/app/advisor_create_intake/service.py apps/api/app/llm/service.py apps/api/tests/test_llm_service.py apps/api/tests/test_advisor_create_intake_service.py
git commit -m "feat: upgrade advisor direction candidate engine"
```

### Task 4: Rebuild the create-page form into type-select, persona mode, and direction mode

**Files:**
- Modify: `apps/web/src/components/advisors/advisor-build-form.tsx`
- Modify: `apps/web/src/components/advisors/advisor-build-form.test.tsx`
- Modify: `apps/web/src/app/globals.css`

- [ ] **Step 1: Write failing UI tests for the new flow**

```ts
// apps/web/src/components/advisors/advisor-build-form.test.tsx
it("starts on creation type selection", () => {
  render(<AdvisorBuildForm onCreated={vi.fn()} />);

  expect(screen.getByRole("button", { name: "创建人物顾问" })).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "创建方向顾问" })).toBeInTheDocument();
  expect(screen.queryByLabelText("想创建谁？")).toBeNull();
});

it("shows persona-first inputs after choosing persona mode", () => {
  render(<AdvisorBuildForm onCreated={vi.fn()} />);

  fireEvent.click(screen.getByRole("button", { name: "创建人物顾问" }));

  expect(screen.getByLabelText("人物名或人物名 + 简短身份")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "开始生成人物顾问" })).toBeInTheDocument();
});

it("shows direction-first inputs after choosing direction mode", () => {
  render(<AdvisorBuildForm onCreated={vi.fn()} />);

  fireEvent.click(screen.getByRole("button", { name: "创建方向顾问" }));

  expect(screen.getByLabelText("我希望这个顾问帮我做什么")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "生成推荐方向" })).toBeInTheDocument();
});

it("renders one primary candidate and two alternatives for direction mode", async () => {
  vi.mocked(requestAdvisorCreateIntake).mockResolvedValue({
    mode: "candidate_choice",
    normalizedNeed: "用户需要一个更偏交易纪律的投资顾问。",
    candidates: [
      {
        key: "primary",
        name: "交易纪律复盘顾问",
        candidateType: "advisor_direction",
        candidateRank: "primary",
        generationSource: "llm",
        coreLens: "先复盘动作，再校准纪律。",
        whyFit: "最贴近追高交易纠偏。",
        limitations: "不提供实时荐股。",
        prefill: { name: "交易纪律复盘顾问" },
      },
      {
        key: "alt-1",
        name: "仓位与风险暴露判断顾问",
        candidateType: "advisor_direction",
        candidateRank: "alternative",
        generationSource: "llm",
        coreLens: "聚焦仓位与暴露。",
        whyFit: "适合作为备选风险视角。",
        limitations: "不替代财务顾问。",
        prefill: { name: "仓位与风险暴露判断顾问" },
      },
      {
        key: "alt-2",
        name: "投资假设校准顾问",
        candidateType: "advisor_direction",
        candidateRank: "alternative",
        generationSource: "llm",
        coreLens: "先拆假设，再校准判断。",
        whyFit: "适合复盘判断依据。",
        limitations: "不提供收益承诺。",
        prefill: { name: "投资假设校准顾问" },
      },
    ],
  });

  render(<AdvisorBuildForm onCreated={vi.fn()} />);
  fireEvent.click(screen.getByRole("button", { name: "创建方向顾问" }));
  fireEvent.change(screen.getByLabelText("我希望这个顾问帮我做什么"), {
    target: { value: "帮我复盘追高买入" },
  });
  fireEvent.click(screen.getByRole("button", { name: "生成推荐方向" }));

  expect(await screen.findByText("交易纪律复盘顾问")).toBeInTheDocument();
  expect(screen.getByText("主推荐")).toBeInTheDocument();
  expect(screen.getAllByText("备选方向")).toHaveLength(2);
});
```

- [ ] **Step 2: Run the create-page tests to verify the current UI fails**

Run:

```bash
pnpm --filter web test -- --run src/components/advisors/advisor-build-form.test.tsx
```

Expected:

- FAIL because the page currently renders a single shared form with no type-selection state or primary/alternative candidate layout.

- [ ] **Step 3: Refactor the form state machine and request payloads**

```tsx
// apps/web/src/components/advisors/advisor-build-form.tsx
type CreationMode = "unselected" | "persona" | "direction";
type BuildFormView =
  | "type_select"
  | "persona_idle"
  | "direction_idle"
  | "analyzing"
  | "candidate_choice"
  | "draft_confirm";

const [creationMode, setCreationMode] = useState<CreationMode>("unselected");
const [view, setView] = useState<BuildFormView>("type_select");

function chooseCreationMode(nextMode: Exclude<CreationMode, "unselected">) {
  setCreationMode(nextMode);
  setCandidates([]);
  setPrefill(null);
  setMessage("");
  setName("");
  setUseCase("");
  setNotes("");
  setView(nextMode === "persona" ? "persona_idle" : "direction_idle");
}

async function handleIntake(event: React.FormEvent<HTMLFormElement>) {
  event.preventDefault();
  if (creationMode === "unselected") {
    setMessage("先选择你要创建的是人物顾问，还是方向顾问。");
    return;
  }
  const result = await requestAdvisorCreateIntake({
    creationType: creationMode,
    query: name.trim(),
    useCase: useCase.trim() || undefined,
    notes: notes.trim() || undefined,
  });
  if (result.mode === "direct_build") {
    applyPrefill(result.prefill);
    return;
  }
  setCandidates(result.candidates);
  setView("candidate_choice");
}
```

```tsx
// apps/web/src/components/advisors/advisor-build-form.tsx
const primaryCandidate = candidates.find((item) => item.candidateRank === "primary") ?? candidates[0];
const alternativeCandidates = candidates.filter((item) => item !== primaryCandidate);
```

- [ ] **Step 4: Add the new UI layout and CSS hooks**

```tsx
// apps/web/src/components/advisors/advisor-build-form.tsx
{view === "type_select" ? (
  <section className="advisor-build-type-grid" aria-label="创建顾问类型">
    <button type="button" className="advisor-build-type-card" onClick={() => chooseCreationMode("persona")}>
      <strong>创建人物顾问</strong>
      <p>输入人物名或人物名 + 简短身份，直接进入人物顾问生成。</p>
    </button>
    <button type="button" className="advisor-build-type-card" onClick={() => chooseCreationMode("direction")}>
      <strong>创建方向顾问</strong>
      <p>先描述你希望顾问帮你做什么，再从推荐方向里选择。</p>
    </button>
  </section>
) : null}
```

```css
/* apps/web/src/app/globals.css */
.advisor-build-type-grid {
  display: grid;
  gap: 16px;
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.advisor-build-type-card {
  border: 1px solid var(--line-soft);
  border-radius: 24px;
  padding: 20px;
  text-align: left;
  background: linear-gradient(180deg, rgba(255,255,255,0.92), rgba(248,246,240,0.96));
}

.advisor-build-candidate-primary {
  border: 1px solid rgba(28, 84, 61, 0.22);
  box-shadow: 0 18px 48px rgba(28, 84, 61, 0.08);
}

.advisor-build-candidate-badge {
  display: inline-flex;
  align-items: center;
  border-radius: 999px;
  padding: 4px 10px;
  font-size: 12px;
}
```

- [ ] **Step 5: Run the create-page tests, typecheck, and commit**

Run:

```bash
pnpm --filter web test -- --run src/components/advisors/advisor-build-form.test.tsx
pnpm --filter web exec tsc --noEmit
```

Expected:

- Form tests pass with the explicit type-selection flow.
- TypeScript passes with the updated API contracts and candidate metadata.

Commit:

```bash
git add apps/web/src/components/advisors/advisor-build-form.tsx apps/web/src/components/advisors/advisor-build-form.test.tsx apps/web/src/app/globals.css apps/web/src/lib/api.ts apps/web/src/lib/api.test.ts
git commit -m "feat: split advisor create page by persona and direction flows"
```

### Task 5: Document the new flow and run the full targeted verification suite

**Files:**
- Modify: `docs/v1-runbook.md`

- [ ] **Step 1: Write the runbook updates first**

```md
<!-- docs/v1-runbook.md -->
## 顾问创建入口分流

- `/advisors/new` 现在先要求用户选择：
  - `创建人物顾问`
  - `创建方向顾问`
- 人物顾问输入人物名或“人物名 + 简短身份”，提交后直接进入 build 草稿确认。
- 方向顾问先描述希望顾问帮助完成的能力，再返回 `1 个主推荐 + 2 个备选方向`。
- `POST /api/advisor-create/intake` 请求现在必须包含 `creationType`，例如：`{"creationType":"direction","query":"我想做一个帮助我复盘美股交易的顾问","useCase":"重点复盘追高和仓位失控"}`
- 当 `LLM_PROVIDER=stub` 或候选生成失败时，系统会回退到模板骨架，但仍会做 query-aware 命名，而不是直接返回固定模板名。
```

- [ ] **Step 2: Run the full targeted verification suite**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_llm_service.py apps/api/tests/test_advisor_create_intake_service.py apps/api/tests/test_advisor_create_intake_route.py -q
pnpm --filter web test -- --run src/lib/api.test.ts src/components/advisors/advisor-build-form.test.tsx
pnpm --filter web exec tsc --noEmit
```

Expected:

- All intake and LLM tests pass.
- All create-page frontend tests pass.
- TypeScript emits no errors.

- [ ] **Step 3: Do one manual browser smoke check**

Run:

```bash
pnpm dev
```

Verify manually:

- `/advisors/new` first shows type selection.
- `创建人物顾问` goes straight to draft confirm after intake.
- `创建方向顾问` shows one highlighted primary candidate and two alternatives.
- A direction-like investment query no longer always renders only `投资决策复盘顾问` and `反脆弱风险判断顾问`.

- [ ] **Step 4: Commit the docs and verification-only changes**

```bash
git add docs/v1-runbook.md
git commit -m "docs: document advisor create type split flow"
```

- [ ] **Step 5: Record final status in git**

```bash
git status
```

Expected:

- Clean working tree, or only intentional generated files such as `apps/web/next-env.d.ts` if they changed during dev.
