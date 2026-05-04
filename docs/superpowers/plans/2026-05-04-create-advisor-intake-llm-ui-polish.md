# Create Advisor Intake LLM + UI Polish Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade `/advisors/new` so vague advisor-creation needs use LLM-generated candidate directions with template fallback, while slimming the candidate card UI without changing the main consult/chat/router flows.

**Architecture:** Keep `POST /api/advisor-create/intake` as the single intake entry. The backend adds a semi-structured intake-candidate generation path that uses `query + useCase + notes`, validates strict JSON, and falls back to the existing template scorer when the provider is `stub`, the model times out, or the payload is malformed. The frontend keeps the same state machine but removes source-engine pills and turns candidate cards into content-first selectors with a compact right-aligned CTA.

**Tech Stack:** FastAPI, Pydantic, Python LLM client helpers, React, Next.js App Router, Vitest, pytest

---

## File Map

- Modify: `apps/api/app/llm/service.py`
- Modify: `apps/api/app/advisor_create_intake/service.py`
- Modify: `apps/api/tests/test_llm_service.py`
- Modify: `apps/api/tests/test_advisor_create_intake_service.py`
- Modify: `apps/api/tests/test_advisor_create_intake_route.py`
- Modify: `apps/web/src/components/advisors/advisor-build-form.tsx`
- Modify: `apps/web/src/components/advisors/advisor-build-form.test.tsx`
- Modify: `apps/web/src/app/globals.css`
- Modify: `.env.example`
- Modify: `docs/v1-runbook.md`

The backend changes are scoped to intake-only candidate generation and must not touch `/api/router`, `/chat`, or `/compare`. The frontend changes stay inside the create page form and shared styling; no homepage or advisor discovery flow changes are required.

### Task 1: Add LLM-backed intake candidate generation with template fallback

**Files:**
- Modify: `apps/api/app/llm/service.py`
- Modify: `apps/api/app/advisor_create_intake/service.py`
- Modify: `apps/api/tests/test_llm_service.py`
- Modify: `apps/api/tests/test_advisor_create_intake_service.py`
- Modify: `apps/api/tests/test_advisor_create_intake_route.py`

- [ ] **Step 1: Write the failing LLM prompt and fallback tests**

```python
# apps/api/tests/test_llm_service.py
from app.llm.service import (
    build_chat_messages,
    build_create_intake_messages,
    parse_create_intake_candidates,
)


def test_build_chat_messages_includes_persona_and_user_question():
    messages = build_chat_messages(
        persona_name="Steve Jobs",
        persona_summary="Sharp product judgment.",
        question="How should I simplify this product?",
        retrieval_summary=None,
    )

    assert messages[0]["role"] == "system"
    assert "Steve Jobs" in messages[0]["content"]
    assert messages[-1] == {
        "role": "user",
        "content": "How should I simplify this product?",
    }


def test_build_create_intake_messages_include_use_case_and_template_hints():
    messages = build_create_intake_messages(
        query="AI 增长顾问",
        use_case="面向出海 SaaS 产品，帮我拆增长动作",
        notes="偏内容增长与转化",
        template_hints=[
            {
                "key": "content-growth-chinese",
                "name": "中文内容增长顾问",
                "coreLens": "把内容问题拆成定位、选题、传播和转化闭环。",
                "focus": "中文内容增长与传播",
                "useCase": "帮助用户优化账号定位、选题和增长动作",
                "bestFor": ["账号定位", "内容增长"],
                "notBestFor": ["平台违规申诉"],
            }
        ],
    )

    assert messages[0]["role"] == "system"
    assert "Return strict JSON only" in messages[0]["content"]
    assert "面向出海 SaaS 产品，帮我拆增长动作" in messages[0]["content"]
    assert "中文内容增长顾问" in messages[0]["content"]
    assert messages[-1] == {"role": "user", "content": "用户原始输入：AI 增长顾问"}


def test_parse_create_intake_candidates_rejects_invalid_payload():
    assert parse_create_intake_candidates("not-json") is None
    assert (
        parse_create_intake_candidates(
            '{"normalizedNeed":"需要增长顾问","candidates":[]}'
        )
        is None
    )
```

```python
# apps/api/tests/test_advisor_create_intake_service.py
from app.advisor_create_intake import service as intake_service
from app.advisor_create_intake.service import create_intake


def test_create_intake_prefers_llm_candidates_for_vague_need(monkeypatch):
    monkeypatch.setattr(
        intake_service,
        "generate_create_intake_candidates",
        lambda query, use_case, notes, template_hints: {
            "normalizedNeed": "用户想创建一个更偏内容转化的增长顾问。",
            "candidates": [
                {
                    "key": "llm-content-growth",
                    "name": "出海内容转化顾问",
                    "candidateType": "advisor_direction",
                    "coreLens": "围绕获客内容、转化链路和复用机制拆解增长动作。",
                    "whyFit": "你的需求同时提到了 AI 增长和出海 SaaS，因此更适合内容转化导向。",
                    "limitations": "不提供平台违规绕过建议。",
                    "prefill": {
                        "name": "出海内容转化顾问",
                        "focus": "出海 SaaS 内容增长与转化优化",
                        "useCase": "帮助拆解内容获客与转化动作",
                        "categories": ["增长", "内容", "SaaS"],
                        "bestFor": ["内容选题", "转化路径"],
                        "notBestFor": ["违规投放"],
                        "notes": "强调内容到转化的闭环。",
                    },
                }
            ],
        },
    )

    result = create_intake(
        {
            "query": "AI 增长顾问",
            "useCase": "面向出海 SaaS 产品，帮我拆增长动作",
            "notes": "偏内容增长与转化",
        }
    )

    assert result.mode == "candidate_choice"
    assert result.normalizedNeed == "用户想创建一个更偏内容转化的增长顾问。"
    assert result.candidates[0].name == "出海内容转化顾问"
    assert result.candidates[0].whyFit.startswith("你的需求同时提到了 AI 增长")


def test_create_intake_falls_back_to_templates_when_llm_returns_none(monkeypatch):
    monkeypatch.setattr(
        intake_service,
        "generate_create_intake_candidates",
        lambda query, use_case, notes, template_hints: None,
    )

    result = create_intake(
        {
            "query": "我想找一个更会做投资判断的人",
            "useCase": "帮我复盘投资决策",
        }
    )

    assert result.mode == "candidate_choice"
    assert len(result.candidates) == 3
    assert result.candidates[0].prefill.name
```

```python
# apps/api/tests/test_advisor_create_intake_route.py
from fastapi.testclient import TestClient

from app.main import create_app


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


def test_create_intake_route_accepts_use_case_context():
    client = TestClient(create_app())

    response = client.post(
        "/api/advisor-create/intake",
        json={
            "query": "AI 增长顾问",
            "useCase": "面向出海 SaaS 产品，帮我拆增长动作",
            "notes": "偏内容增长与转化",
        },
    )

    assert response.status_code == 200
```

- [ ] **Step 2: Run the backend tests to verify they fail**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_llm_service.py apps/api/tests/test_advisor_create_intake_service.py apps/api/tests/test_advisor_create_intake_route.py -q
```

Expected:

- FAIL because `build_create_intake_messages`, `parse_create_intake_candidates`, and `generate_create_intake_candidates` do not exist yet.

- [ ] **Step 3: Add intake LLM prompt building and strict JSON parsing**

```python
# apps/api/app/llm/service.py
class CreateIntakeCandidatePayload(BaseModel):
    key: str
    name: str
    candidateType: str
    coreLens: str
    whyFit: str
    limitations: str
    prefill: dict[str, object]


class CreateIntakeCandidatesPayload(BaseModel):
    normalizedNeed: str
    candidates: list[CreateIntakeCandidatePayload]


def build_create_intake_messages(
    query: str,
    use_case: str | None,
    notes: str | None,
    template_hints: list[dict[str, object]],
) -> list[ChatMessage]:
    template_lines = [
        json.dumps(template_hint, ensure_ascii=False)
        for template_hint in template_hints[:5]
    ]
    system_prompt = "\n".join(
        [
            "You are a creation-intake assistant for a Chinese advisor-building app.",
            "Decide 2 to 3 new advisor directions for a vague creation request.",
            "Return strict JSON only, without markdown fences.",
            'JSON schema: {"normalizedNeed":"...","candidates":[{"key":"...","name":"...","candidateType":"advisor_direction","coreLens":"...","whyFit":"...","limitations":"...","prefill":{"name":"...","focus":"...","useCase":"...","categories":["..."],"bestFor":["..."],"notBestFor":["..."],"notes":"..."}}]}',
            "Each candidate must be in Simplified Chinese.",
            "Use the user's query, use case, and notes together.",
            "Keep each field concise and practical.",
            f"Use case: {use_case or '(none)'}",
            f"Notes: {notes or '(none)'}",
            "Reference templates:",
            *(template_lines or ['{"key":"fallback","name":"通用顾问方向"}']),
        ]
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"用户原始输入：{query}"},
    ]


def parse_create_intake_candidates(text: str) -> CreateIntakeCandidatesPayload | None:
    candidate = text.strip()
    if not candidate:
        return None
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start >= 0 and end > start:
        candidate = candidate[start : end + 1]
    try:
        payload = json.loads(candidate)
        parsed = CreateIntakeCandidatesPayload.model_validate(payload)
    except Exception:
        return None
    if not parsed.candidates:
        return None
    return parsed


def generate_create_intake_candidates(
    query: str,
    use_case: str | None,
    notes: str | None,
    template_hints: list[dict[str, object]],
) -> CreateIntakeCandidatesPayload | None:
    provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()
    if provider == "stub":
        return None

    model_override = get_setting("ADVISOR_CREATE_INTAKE_MODEL")
    client = create_llm_client(model_override=model_override or None)
    result = client.generate(
        build_create_intake_messages(
            query=query,
            use_case=use_case,
            notes=notes,
            template_hints=template_hints,
        )
    )
    return parse_create_intake_candidates(result.answer)
```

- [ ] **Step 4: Wire the intake service to prefer LLM output and fall back to templates**

```python
# apps/api/app/advisor_create_intake/service.py
from app.llm.service import generate_create_intake_candidates


def _serialize_template_hint(template: CreateDirectionTemplate) -> dict[str, object]:
    return {
        "key": template.key,
        "name": template.name,
        "candidateType": template.candidateType,
        "coreLens": template.coreLens,
        "focus": template.focus,
        "useCase": template.useCase,
        "bestFor": template.bestFor,
        "notBestFor": template.notBestFor,
    }


def _candidate_from_payload(payload: dict[str, object]) -> AdvisorCreateCandidate:
    return AdvisorCreateCandidate.model_validate(payload)


def _fallback_candidates(query: str) -> list[AdvisorCreateCandidate]:
    scored: list[tuple[int, CreateDirectionTemplate]] = []
    lowered = query.lower()
    for template in CREATE_DIRECTION_TEMPLATES:
        score = sum(1 for signal in template.fitSignals if signal.lower() in lowered)
        if score > 0:
            scored.append((score, template))
    scored.sort(key=lambda item: (-item[0], item[1].key))
    selected = [template for _, template in scored[:3]]
    if len(selected) < 3:
        selected_keys = {template.key for template in selected}
        for template in CREATE_DIRECTION_TEMPLATES:
            if template.key in selected_keys:
                continue
            selected.append(template)
            selected_keys.add(template.key)
            if len(selected) == 3:
                break
    return [_candidate_from_template(query, template) for template in selected]


def create_intake(payload: dict[str, object]) -> AdvisorCreateIntakeResponse:
    request = AdvisorCreateIntakeRequest.model_validate(payload)
    query = request.query
    if _looks_like_named_target(query):
        return AdvisorCreateIntakeResponse(
            mode="direct_build",
            normalizedQuery=query,
            prefill=_build_direct_prefill(query, request.useCase, request.notes),
        )

    llm_payload = generate_create_intake_candidates(
        query=query,
        use_case=request.useCase,
        notes=request.notes,
        template_hints=[_serialize_template_hint(template) for template in CREATE_DIRECTION_TEMPLATES],
    )
    if llm_payload is not None:
        try:
            return AdvisorCreateIntakeResponse(
                mode="candidate_choice",
                normalizedNeed=llm_payload.normalizedNeed,
                candidates=[
                    _candidate_from_payload(candidate.model_dump())
                    for candidate in llm_payload.candidates[:3]
                ],
            )
        except Exception:
            pass

    return AdvisorCreateIntakeResponse(
        mode="candidate_choice",
        normalizedNeed=f"用户需要一个更贴近“{query}”的新顾问方向。",
        candidates=_fallback_candidates(query),
    )
```

- [ ] **Step 5: Run the backend tests to verify they pass**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_llm_service.py apps/api/tests/test_advisor_create_intake_service.py apps/api/tests/test_advisor_create_intake_route.py -q
```

Expected:

- PASS with the new intake prompt/parsing tests and the existing create-intake route coverage.

- [ ] **Step 6: Commit**

```bash
git add apps/api/app/llm/service.py \
  apps/api/app/advisor_create_intake/service.py \
  apps/api/tests/test_llm_service.py \
  apps/api/tests/test_advisor_create_intake_service.py \
  apps/api/tests/test_advisor_create_intake_route.py
git commit -m "feat: add llm-driven advisor intake candidates"
```

### Task 2: Polish the candidate-choice UI and remove source-engine pills

**Files:**
- Modify: `apps/web/src/components/advisors/advisor-build-form.tsx`
- Modify: `apps/web/src/components/advisors/advisor-build-form.test.tsx`
- Modify: `apps/web/src/app/globals.css`

- [ ] **Step 1: Write the failing frontend tests for the new candidate card structure**

```tsx
// apps/web/src/components/advisors/advisor-build-form.test.tsx
it("does not show source engine pills on the create page", () => {
  render(<AdvisorBuildForm onCreated={vi.fn()} />);

  expect(screen.queryByText("Tavily")).toBeNull();
  expect(screen.queryByText("DuckDuckGo")).toBeNull();
  expect(screen.queryByText("可选 SearXNG")).toBeNull();
});

it("renders compact candidate cards with a small action label", async () => {
  vi.mocked(requestAdvisorCreateIntake).mockResolvedValue({
    mode: "candidate_choice",
    normalizedNeed: "用户需要一个更偏内容转化的增长顾问。",
    candidates: [
      {
        key: "llm-content-growth",
        name: "出海内容转化顾问",
        candidateType: "advisor_direction",
        coreLens: "围绕获客内容、转化链路和复用机制拆解增长动作。",
        whyFit: "你的需求同时提到了 AI 增长、出海 SaaS 和内容转化。",
        limitations: "不提供平台违规绕过建议。",
        prefill: {
          name: "出海内容转化顾问",
        },
      },
    ],
  });

  render(<AdvisorBuildForm onCreated={vi.fn()} />);
  fireEvent.change(screen.getByLabelText("想创建谁？"), {
    target: { value: "AI 增长顾问" },
  });
  fireEvent.change(screen.getByLabelText("希望 TA 主要帮你做什么？"), {
    target: { value: "面向出海 SaaS 产品，帮我拆增长动作" },
  });
  fireEvent.click(screen.getByRole("button", { name: "开始判断并生成" }));

  expect(await screen.findByText("为什么适合你")).toBeInTheDocument();
  expect(screen.getByText("适用边界")).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "按此方向创建" })).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "按这个方向创建" })).toBeNull();
});
```

- [ ] **Step 2: Run the frontend tests to verify they fail**

Run:

```bash
pnpm --filter web test -- --run src/components/advisors/advisor-build-form.test.tsx
```

Expected:

- FAIL because the current UI still renders source pills and the candidate CTA text is still `按这个方向创建`.

- [ ] **Step 3: Update the candidate section markup to be content-first**

```tsx
// apps/web/src/components/advisors/advisor-build-form.tsx
<div className="advisor-build-stage-head">
  <div>
    <p className="advisor-build-stage-eyebrow">第一步</p>
    <h2>先告诉系统，你想生成谁</h2>
    <p>
      先描述你想创建的人物、主题或顾问方向。系统会先判断是直接生成初稿，还是先给你几个候选方向。
    </p>
  </div>
</div>

{view === "candidate_choice" ? (
  <section aria-label="候选顾问方向" className="advisor-build-stage advisor-build-stage-secondary">
    <div className="advisor-build-stage-head advisor-build-stage-head-inline">
      <div>
        <p className="advisor-build-stage-eyebrow">方向判断</p>
        <h2>先选一个更贴近你需求的创建方向</h2>
        <p>系统会根据你的输入给出 2 到 3 个新顾问方向建议，再进入生成初稿。</p>
      </div>
      <button
        type="button"
        className="advisor-build-inline-reset"
        onClick={resetToIdle}
      >
        重新描述我的需求
      </button>
    </div>
    {candidates.map((candidate) => (
      <article key={candidate.key} className="advisor-build-candidate-card">
        <div className="advisor-build-candidate-copy">
          <strong>{candidate.name}</strong>
          <p>{candidate.coreLens}</p>
        </div>
        <dl className="advisor-build-candidate-meta">
          <div>
            <dt>为什么适合你</dt>
            <dd>{candidate.whyFit}</dd>
          </div>
          <div>
            <dt>适用边界</dt>
            <dd>{candidate.limitations}</dd>
          </div>
        </dl>
        <div className="advisor-build-candidate-actions">
          <button
            type="button"
            className="advisor-build-card-cta"
            onClick={() => applyCandidate(candidate)}
          >
            按此方向创建
          </button>
        </div>
      </article>
    ))}
  </section>
) : null}
```

- [ ] **Step 4: Slim the CSS so candidate cards read before they shout**

```css
/* apps/web/src/app/globals.css */
.advisor-build-candidate-card {
  display: grid;
  gap: 0.9rem;
  padding: 1rem 1.05rem;
  border-radius: 22px;
  border: 1px solid rgba(47, 122, 120, 0.12);
  background: rgba(255, 255, 255, 0.72);
}

.advisor-build-candidate-copy {
  display: grid;
  gap: 0.38rem;
}

.advisor-build-candidate-copy strong {
  color: var(--ink-strong);
  font-size: 1rem;
}

.advisor-build-candidate-copy p,
.advisor-build-candidate-meta dd {
  margin: 0;
  color: var(--muted);
  font-size: 0.92rem;
  line-height: 1.62;
}

.advisor-build-candidate-meta {
  display: grid;
  gap: 0.72rem;
  margin: 0;
}

.advisor-build-candidate-meta dt {
  margin: 0 0 0.18rem;
  color: var(--accent-strong);
  font-size: 0.8rem;
  font-weight: 760;
}

.advisor-build-candidate-actions {
  display: flex;
  justify-content: flex-end;
}

.advisor-build-card-cta,
.advisor-build-inline-reset {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 2.25rem;
  padding: 0.55rem 0.9rem;
  border-radius: 999px;
  font-size: 0.88rem;
  font-weight: 760;
}

.advisor-build-card-cta {
  border: 0;
  background: linear-gradient(180deg, #2b726f 0%, #1f5d5b 100%);
  color: #f7fcfb;
  box-shadow: 0 8px 16px rgba(31, 93, 91, 0.12);
}

.advisor-build-inline-reset {
  border: 1px solid rgba(47, 122, 120, 0.14);
  background: rgba(255, 255, 255, 0.72);
  color: var(--accent-strong);
}
```

- [ ] **Step 5: Run the frontend tests to verify they pass**

Run:

```bash
pnpm --filter web test -- --run src/components/advisors/advisor-build-form.test.tsx
```

Expected:

- PASS with the updated source-pill removal and candidate-card behavior assertions.

- [ ] **Step 6: Commit**

```bash
git add apps/web/src/components/advisors/advisor-build-form.tsx \
  apps/web/src/components/advisors/advisor-build-form.test.tsx \
  apps/web/src/app/globals.css
git commit -m "feat: polish advisor intake candidate cards"
```

### Task 3: Document the new intake model override and run final verification

**Files:**
- Modify: `.env.example`
- Modify: `docs/v1-runbook.md`
- Test: `apps/api/tests/test_advisor_create_intake_service.py`
- Test: `apps/api/tests/test_advisor_create_intake_route.py`
- Test: `apps/web/src/components/advisors/advisor-build-form.test.tsx`
- Test: `apps/api/tests/test_llm_service.py`

- [ ] **Step 1: Update `.env.example` and the runbook**

```bash
# .env.example
ADVISOR_ROUTER_LLM_MODEL=
FOLLOW_UP_SUGGESTIONS_MODEL=

# Advisor creation
ADVISOR_CREATION_ENABLED=false
ADVISOR_CREATION_MODEL=
ADVISOR_CREATE_INTAKE_MODEL=
ADVISOR_DARWIN_LITE_ENABLED=true
```

```md
<!-- docs/v1-runbook.md -->
- `ADVISOR_CREATE_INTAKE_MODEL`：只覆盖创建页“方向判断”这一次 LLM 调用；留空时沿用当前 provider 默认模型
- 当 `LLM_PROVIDER=stub`、模型超时或返回非法 JSON 时，`/api/advisor-create/intake` 会自动回退到模板候选
- 创建页候选卡片不再显示搜索引擎品牌，只展示方向说明与创建动作
```

- [ ] **Step 2: Run focused regression tests**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_llm_service.py apps/api/tests/test_advisor_create_intake_service.py apps/api/tests/test_advisor_create_intake_route.py -q
pnpm --filter web test -- --run src/components/advisors/advisor-build-form.test.tsx
```

Expected:

- PASS with the LLM intake fallback coverage and the UI candidate-card coverage.

- [ ] **Step 3: Run final smoke checks**

Run:

```bash
pnpm --filter web exec tsc --noEmit
PYTHONPATH=apps/api pytest apps/api/tests/test_llm_service.py apps/api/tests/test_advisor_create_intake_service.py apps/api/tests/test_advisor_create_intake_route.py -q
```

Expected:

- PASS

- [ ] **Step 4: Commit**

```bash
git add .env.example docs/v1-runbook.md
git commit -m "docs: describe advisor intake llm fallback"
```

## Self-Review

- Spec coverage:
  - `query + useCase + notes` 参与模糊需求方向生成：Task 1
  - LLM 半结构化生成并严格 JSON 校验：Task 1
  - LLM 失败时模板兜底：Task 1
  - 去掉搜索引擎 pills：Task 2
  - 候选卡片改为内容优先、小按钮 CTA：Task 2
  - 新增 `ADVISOR_CREATE_INTAKE_MODEL` 配置与文档：Task 3
- Placeholder scan:
  - No `TODO`, `TBD`, or “implement later”
  - Each task includes concrete files, commands, and expected outcomes
- Type consistency:
  - Backend LLM helper returns `normalizedNeed + candidates`
  - Intake route shape remains `direct_build | candidate_choice`
  - Candidate CTA copy is consistently `按此方向创建`
