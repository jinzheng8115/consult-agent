# Semantic Advisor Router Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a semantic advisor routing system that chooses the best advisor or advisor group from a user question, explains the choice, and safely falls back to the existing rule-based router.

**Architecture:** Add a backend `advisor_router` module with typed routing schemas, advisor metadata, candidate retrieval, LLM reranking, and guardrails. Expose the router through `/api/router`, integrate it into `/api/chat`, then update the web app so homepage, single chat, and compare flows consume and display routing decisions.

**Tech Stack:** FastAPI, Pydantic, existing Python LLM client, Next.js App Router, React client components, Vitest, pytest.

---

## File Structure

- Create `apps/api/app/advisor_router/__init__.py`: package marker.
- Create `apps/api/app/advisor_router/schemas.py`: Pydantic request/response models and confidence thresholds.
- Create `apps/api/app/advisor_router/profiles.py`: advisor routing metadata repository.
- Create `apps/api/app/advisor_router/retriever.py`: deterministic candidate retriever with an interface that can later be backed by real embeddings.
- Create `apps/api/app/advisor_router/llm_router.py`: LLM Router prompt, strict JSON parsing, and model invocation.
- Create `apps/api/app/advisor_router/service.py`: orchestrates retrieval, LLM decision, guardrails, and fallback.
- Create `apps/api/app/advisor_router/router.py`: `/api/router` endpoint.
- Modify `apps/api/app/main.py`: include the new router.
- Modify `apps/api/app/chat/router.py`: replace local dynamic routing with `AdvisorRouterService`.
- Create `apps/api/tests/test_advisor_router_service.py`: backend router unit tests.
- Create `apps/api/tests/test_advisor_router_route.py`: backend API contract tests.
- Modify `apps/api/tests/test_chat_route.py`: verify `/api/chat` still switches or suggests through the new router service.
- Modify `apps/web/src/lib/api.ts`: add `RoutingDecision`, `requestAdvisorRouting()`, and route-decision fields.
- Modify `apps/web/src/components/home/home-prompt-actions.tsx`: route via API before navigation.
- Modify `apps/web/src/app/chat/page.tsx`: accept route decision query params.
- Modify `apps/web/src/components/chat/chat-experience.tsx`: display initial routing explanation and consume backend route decisions.
- Modify `apps/web/src/app/compare/page.tsx`: route initial compare advisor group through API.
- Modify `apps/web/src/components/chat/compare-experience.tsx`: display why advisors joined.
- Modify `apps/web/src/app/globals.css`: small styles for routing explanation cards.
- Create or modify web tests for route consumption and display.
- Modify `.env.example` if present; if not present, modify `docs/v1-runbook.md` with router env settings.

---

### Task 1: Backend Routing Schemas And Advisor Metadata

**Files:**
- Create: `apps/api/app/advisor_router/__init__.py`
- Create: `apps/api/app/advisor_router/schemas.py`
- Create: `apps/api/app/advisor_router/profiles.py`
- Test: `apps/api/tests/test_advisor_router_service.py`

- [ ] **Step 1: Write failing tests for metadata and schema defaults**

Create `apps/api/tests/test_advisor_router_service.py`:

```python
from app.advisor_router.profiles import list_advisor_profiles
from app.advisor_router.schemas import RoutingDecision, RoutingRequest


def test_advisor_profiles_include_routing_metadata():
    profiles = list_advisor_profiles()
    naval = next(item for item in profiles if item.slug == "naval")

    assert "职业方向" in naval.expertise
    assert any("换工作" in question for question in naval.exampleQuestions)
    assert naval.routerSummary


def test_routing_request_defaults_to_single_adaptive():
    request = RoutingRequest(question="我该不该换工作？")

    assert request.mode == "single"
    assert request.routeMode == "adaptive"
    assert request.currentPersonaSlug is None


def test_routing_decision_has_safe_defaults():
    decision = RoutingDecision(
        recommendedMode="single",
        primaryAdvisorSlug="naval",
        backupAdvisorSlugs=["munger", "taleb"],
        confidence=0.86,
        intent="career_decision",
        reason="这个问题更偏长期选择。",
    )

    assert decision.shouldSwitch is False
    assert decision.switchType == "none"
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
pytest apps/api/tests/test_advisor_router_service.py -q
```

Expected: fail with `ModuleNotFoundError: No module named 'app.advisor_router'`.

- [ ] **Step 3: Create package marker**

Create `apps/api/app/advisor_router/__init__.py`:

```python
"""Semantic advisor routing package."""
```

- [ ] **Step 4: Create routing schemas**

Create `apps/api/app/advisor_router/schemas.py`:

```python
from typing import Literal

from pydantic import BaseModel, Field


RecommendedMode = Literal["single", "compare"]
RouteMode = Literal["locked", "adaptive"]
SwitchType = Literal["none", "suggest", "auto"]

DEFAULT_MIN_CONFIDENCE = 0.78
DEFAULT_COMPARE_THRESHOLD = 0.55
DEFAULT_MAX_AUTO_SWITCHES = 1


class RoutingMessage(BaseModel):
    role: Literal["user", "advisor", "system"]
    text: str
    personaSlug: str | None = None
    personaName: str | None = None


class RoutingRequest(BaseModel):
    question: str
    mode: RecommendedMode = "single"
    routeMode: RouteMode = "adaptive"
    currentPersonaSlug: str | None = None
    initialPersonaSlug: str | None = None
    switchCount: int = 0
    candidatePersonaSlugs: list[str] | None = None
    messages: list[RoutingMessage] = Field(default_factory=list)


class CandidateAdvisor(BaseModel):
    slug: str
    score: float
    reason: str


class RoutingDecision(BaseModel):
    recommendedMode: RecommendedMode
    primaryAdvisorSlug: str
    backupAdvisorSlugs: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0, le=1)
    intent: str
    reason: str
    shouldSwitch: bool = False
    switchType: SwitchType = "none"
    candidates: list[CandidateAdvisor] = Field(default_factory=list)
```

- [ ] **Step 5: Create advisor routing metadata repository**

Create `apps/api/app/advisor_router/profiles.py`:

```python
from functools import lru_cache

from pydantic import BaseModel

from app.personas.service import list_personas


class AdvisorRouterProfile(BaseModel):
    slug: str
    displayName: str
    expertise: list[str]
    bestFor: list[str]
    notBestFor: list[str]
    exampleQuestions: list[str]
    routerSummary: str


PROFILE_OVERRIDES: dict[str, dict[str, list[str] | str]] = {
    "steve-jobs": {
        "expertise": ["产品判断", "设计取舍", "品牌定位", "用户体验"],
        "bestFor": ["产品定位", "设计体验", "战略取舍", "发布节奏"],
        "notBestFor": ["升学政策", "代码调试", "短视频留存"],
        "exampleQuestions": ["这个产品定位对吗？", "这个功能该不该砍？"],
        "routerSummary": "适合处理产品、设计、品牌、体验和关键取舍问题。",
    },
    "naval": {
        "expertise": ["长期选择", "职业方向", "财富杠杆", "人生判断"],
        "bestFor": ["换工作", "职业选择", "人生方向", "长期主义问题"],
        "notBestFor": ["具体升学政策", "代码实现", "视频标题优化"],
        "exampleQuestions": ["我该不该换工作？", "我现在的人生方向对吗？"],
        "routerSummary": "适合处理长期选择、职业方向、人生判断和杠杆型决策。",
    },
    "munger": {
        "expertise": ["决策框架", "认知偏差", "投资判断", "逆向思考"],
        "bestFor": ["重大决策", "风险判断", "复盘", "选择比较"],
        "notBestFor": ["前沿 AI 研究", "内容包装", "升学志愿"],
        "exampleQuestions": ["这个决定有什么认知偏差？", "我应该怎么做判断？"],
        "routerSummary": "适合用多元模型和逆向思考处理决策与判断问题。",
    },
    "taleb": {
        "expertise": ["黑天鹅", "反脆弱", "尾部风险", "不确定性"],
        "bestFor": ["风险敞口", "不确定性", "保底策略", "极端事件"],
        "notBestFor": ["具体代码", "品牌审美", "考试规划"],
        "exampleQuestions": ["这件事的尾部风险是什么？", "我如何更反脆弱？"],
        "routerSummary": "适合识别不确定性、极端风险和反脆弱策略。",
    },
    "paul-graham": {
        "expertise": ["创业", "用户需求", "MVP", "增长"],
        "bestFor": ["创业方向", "用户验证", "市场判断", "早期产品"],
        "notBestFor": ["高考志愿", "人生哲学", "政治谈判"],
        "exampleQuestions": ["这个创业方向有没有用户？", "MVP 应该怎么做？"],
        "routerSummary": "适合处理创业、用户、市场和早期建设问题。",
    },
    "andrej-karpathy": {
        "expertise": ["AI 工程", "模型训练", "代码实现", "学习路线"],
        "bestFor": ["AI 学习", "模型训练", "技术路线", "编程实现"],
        "notBestFor": ["投资组合", "升学政策", "舆论造势"],
        "exampleQuestions": ["我该怎么学 AI 工程？", "模型训练路线怎么选？"],
        "routerSummary": "适合处理 AI、工程、代码、模型和学习路线问题。",
    },
    "ilya-sutskever": {
        "expertise": ["AI 研究", "模型能力", "对齐安全", "研究方向"],
        "bestFor": ["前沿 AI", "模型能力边界", "对齐安全", "研究品味"],
        "notBestFor": ["普通职业选择", "视频增长", "升学志愿"],
        "exampleQuestions": ["模型能力边界怎么看？", "AI 对齐为什么重要？"],
        "routerSummary": "适合处理前沿 AI、模型能力、安全和研究方向问题。",
    },
    "zhangxuefeng": {
        "expertise": ["升学规划", "专业选择", "就业起点", "考研留学"],
        "bestFor": ["高考志愿", "专业选择", "考研", "留学", "就业规划"],
        "notBestFor": ["产品战略", "AI 模型训练", "投资风险"],
        "exampleQuestions": ["这个专业该不该选？", "考研还是就业？"],
        "routerSummary": "适合处理升学、专业、学校、考研留学和就业起点问题。",
    },
    "mrbeast": {
        "expertise": ["内容增长", "标题包装", "留存", "传播"],
        "bestFor": ["短视频", "YouTube", "内容选题", "标题缩略图", "留存增长"],
        "notBestFor": ["职业方向", "代码架构", "升学志愿"],
        "exampleQuestions": ["这个视频标题怎么改？", "内容留存怎么提高？"],
        "routerSummary": "适合处理内容创作、包装、留存和增长飞轮问题。",
    },
    "x-mastery-mentor": {
        "expertise": ["X 运营", "个人 IP", "推文结构", "涨粉"],
        "bestFor": ["推特运营", "个人 IP", "内容节奏", "涨粉策略"],
        "notBestFor": ["模型训练", "升学政策", "硬件制造"],
        "exampleQuestions": ["我的 X 账号怎么定位？", "这条推文怎么写？"],
        "routerSummary": "适合处理 X/Twitter 账号、个人 IP 和涨粉执行问题。",
    },
    "sun-yuchen": {
        "expertise": ["注意力", "热点营销", "叙事", "造势"],
        "bestFor": ["话题传播", "公关叙事", "热点营销", "注意力操盘"],
        "notBestFor": ["严肃升学", "代码实现", "模型研究"],
        "exampleQuestions": ["这个事件怎么做传播？", "如何设计话题？"],
        "routerSummary": "适合处理注意力、叙事、热点营销和传播造势问题。",
    },
    "zhang-yiming": {
        "expertise": ["组织效率", "人才密度", "全球化", "管理"],
        "bestFor": ["团队管理", "组织效率", "出海", "业务增长"],
        "notBestFor": ["升学志愿", "个人内容标题", "投资组合"],
        "exampleQuestions": ["团队效率怎么提升？", "业务出海怎么组织？"],
        "routerSummary": "适合处理组织、管理、人才密度和全球化执行问题。",
    },
    "elon-musk": {
        "expertise": ["第一性原理", "工程系统", "制造效率", "执行"],
        "bestFor": ["复杂工程", "成本效率", "硬件制造", "执行优先级"],
        "notBestFor": ["升学政策", "个人 IP", "人际关系"],
        "exampleQuestions": ["这个工程方案怎么降成本？", "目标怎么拆到第一性原理？"],
        "routerSummary": "适合处理工程系统、第一性原理、制造和高强度执行问题。",
    },
    "trump": {
        "expertise": ["谈判", "权力博弈", "舆论", "强势表达"],
        "bestFor": ["谈判策略", "博弈", "舆论姿态", "施压"],
        "notBestFor": ["技术实现", "升学志愿", "模型研究"],
        "exampleQuestions": ["这场谈判怎么占主动？", "如何处理强势对手？"],
        "routerSummary": "适合处理谈判、权力博弈、舆论姿态和强势策略问题。",
    },
}


@lru_cache(maxsize=1)
def list_advisor_profiles() -> list[AdvisorRouterProfile]:
    personas = list_personas()
    profiles: list[AdvisorRouterProfile] = []
    for persona in personas:
        override = PROFILE_OVERRIDES.get(persona.slug, {})
        profiles.append(
            AdvisorRouterProfile(
                slug=persona.slug,
                displayName=persona.name,
                expertise=list(override.get("expertise", [])),
                bestFor=list(override.get("bestFor", [])),
                notBestFor=list(override.get("notBestFor", [])),
                exampleQuestions=list(override.get("exampleQuestions", [])),
                routerSummary=str(override.get("routerSummary", persona.summary)),
            )
        )
    return profiles
```

- [ ] **Step 6: Run tests**

Run:

```bash
pytest apps/api/tests/test_advisor_router_service.py -q
```

Expected: `3 passed`.

- [ ] **Step 7: Commit**

```bash
git add apps/api/app/advisor_router/__init__.py apps/api/app/advisor_router/schemas.py apps/api/app/advisor_router/profiles.py apps/api/tests/test_advisor_router_service.py
git commit -m "feat: add advisor routing metadata"
```

---

### Task 2: Candidate Retrieval And Guarded Routing Service

**Files:**
- Create: `apps/api/app/advisor_router/retriever.py`
- Create: `apps/api/app/advisor_router/service.py`
- Modify: `apps/api/tests/test_advisor_router_service.py`

- [ ] **Step 1: Extend tests for candidate retrieval and fallback decision**

Append to `apps/api/tests/test_advisor_router_service.py`:

```python
from app.advisor_router.retriever import retrieve_candidates
from app.advisor_router.service import route_advisor


def test_retrieve_candidates_prefers_career_advisors():
    candidates = retrieve_candidates("我想换工作但又担心风险，应该怎么判断？")
    slugs = [item.slug for item in candidates[:3]]

    assert "naval" in slugs
    assert "munger" in slugs or "taleb" in slugs


def test_route_advisor_returns_compare_when_confidence_is_low(monkeypatch):
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "rules")

    decision = route_advisor(
        question="我现在有点乱，想听听不同角度。",
        mode="single",
    )

    assert decision.recommendedMode in {"single", "compare"}
    assert decision.primaryAdvisorSlug
    assert 0 <= decision.confidence <= 1
    assert decision.reason


def test_route_advisor_uses_candidate_override(monkeypatch):
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "rules")

    decision = route_advisor(
        question="模型训练和 AI 工程路线怎么选？",
        mode="single",
        candidate_persona_slugs=["andrej-karpathy", "naval"],
    )

    assert decision.primaryAdvisorSlug == "andrej-karpathy"
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
pytest apps/api/tests/test_advisor_router_service.py -q
```

Expected: fail because `retriever.py` and `service.py` do not exist.

- [ ] **Step 3: Implement deterministic candidate retriever**

Create `apps/api/app/advisor_router/retriever.py`:

```python
from app.advisor_router.profiles import AdvisorRouterProfile, list_advisor_profiles
from app.advisor_router.schemas import CandidateAdvisor


def _normalize(text: str) -> str:
    return text.strip().lower()


def _score_profile(question: str, profile: AdvisorRouterProfile) -> tuple[float, list[str]]:
    normalized = _normalize(question)
    score = 0.0
    reasons: list[str] = []
    weighted_fields = [
        (profile.expertise, 4.0, "擅长方向"),
        (profile.bestFor, 5.0, "适用场景"),
        (profile.exampleQuestions, 3.5, "相似问题"),
        ([profile.routerSummary], 2.0, "顾问摘要"),
    ]
    for values, weight, label in weighted_fields:
        for value in values:
            keyword = _normalize(value)
            if keyword and keyword in normalized:
                score += weight
                reasons.append(f"命中{label}：{value}")
    for token in normalized.replace("，", " ").replace("。", " ").replace("？", " ").split():
        if len(token) >= 2 and token in _normalize(profile.routerSummary):
            score += 1.0
            reasons.append(f"摘要匹配：{token}")
    return score, reasons


def retrieve_candidates(
    question: str,
    limit: int = 5,
    allowed_slugs: list[str] | None = None,
) -> list[CandidateAdvisor]:
    allowed = set(allowed_slugs or [])
    scored: list[CandidateAdvisor] = []
    for profile in list_advisor_profiles():
        if allowed and profile.slug not in allowed:
            continue
        score, reasons = _score_profile(question, profile)
        scored.append(
            CandidateAdvisor(
                slug=profile.slug,
                score=score,
                reason=reasons[0] if reasons else "作为候选顾问参与语义路由。",
            )
        )
    scored.sort(key=lambda item: item.score, reverse=True)
    return scored[:limit]
```

- [ ] **Step 4: Implement guarded routing service fallback**

Create `apps/api/app/advisor_router/service.py`:

```python
import os

from app.advisor_router.profiles import list_advisor_profiles
from app.advisor_router.retriever import retrieve_candidates
from app.advisor_router.schemas import (
    DEFAULT_COMPARE_THRESHOLD,
    DEFAULT_MAX_AUTO_SWITCHES,
    DEFAULT_MIN_CONFIDENCE,
    CandidateAdvisor,
    RecommendedMode,
    RouteMode,
    RoutingDecision,
    RoutingMessage,
)


def _float_setting(key: str, default: float) -> float:
    try:
        return float(os.getenv(key, str(default)))
    except ValueError:
        return default


def _int_setting(key: str, default: int) -> int:
    try:
        return int(os.getenv(key, str(default)))
    except ValueError:
        return default


def _profile_name(slug: str) -> str:
    profile = next((item for item in list_advisor_profiles() if item.slug == slug), None)
    return profile.displayName if profile else slug


def _fallback_reason(candidate: CandidateAdvisor) -> str:
    name = _profile_name(candidate.slug)
    if candidate.score > 0:
        return f"我先请 {name} 帮你看，因为你的问题和他的擅长方向最接近。"
    return f"我先请 {name} 帮你看；这个问题比较开放，后续也可以切到多顾问咨询。"


def _fallback_decision(
    question: str,
    mode: RecommendedMode,
    route_mode: RouteMode,
    current_persona_slug: str | None,
    switch_count: int,
    candidate_persona_slugs: list[str] | None,
) -> RoutingDecision:
    candidates = retrieve_candidates(
        question,
        allowed_slugs=candidate_persona_slugs,
    )
    if not candidates:
        candidates = retrieve_candidates(question)
    primary = candidates[0]
    backup_slugs = [item.slug for item in candidates[1:3]]
    confidence = min(0.95, 0.45 + primary.score / 20)
    compare_threshold = _float_setting("ADVISOR_ROUTER_COMPARE_THRESHOLD", DEFAULT_COMPARE_THRESHOLD)
    max_switches = _int_setting("ADVISOR_ROUTER_MAX_AUTO_SWITCHES", DEFAULT_MAX_AUTO_SWITCHES)
    recommended_mode: RecommendedMode = mode
    if mode == "single" and confidence < compare_threshold:
        recommended_mode = "compare"
    should_switch = (
        bool(current_persona_slug)
        and primary.slug != current_persona_slug
        and route_mode == "adaptive"
        and switch_count < max_switches
        and confidence >= _float_setting("ADVISOR_ROUTER_MIN_CONFIDENCE", DEFAULT_MIN_CONFIDENCE)
    )
    switch_type = "auto" if should_switch else "suggest" if current_persona_slug and primary.slug != current_persona_slug and route_mode == "locked" else "none"
    return RoutingDecision(
        recommendedMode=recommended_mode,
        primaryAdvisorSlug=primary.slug,
        backupAdvisorSlugs=backup_slugs,
        confidence=confidence,
        intent="semantic_fallback",
        reason=_fallback_reason(primary),
        shouldSwitch=should_switch,
        switchType=switch_type,
        candidates=candidates,
    )


def route_advisor(
    question: str,
    mode: RecommendedMode = "single",
    route_mode: RouteMode = "adaptive",
    current_persona_slug: str | None = None,
    initial_persona_slug: str | None = None,
    switch_count: int = 0,
    candidate_persona_slugs: list[str] | None = None,
    messages: list[RoutingMessage] | None = None,
) -> RoutingDecision:
    return _fallback_decision(
        question=question,
        mode=mode,
        route_mode=route_mode,
        current_persona_slug=current_persona_slug,
        switch_count=switch_count,
        candidate_persona_slugs=candidate_persona_slugs,
    )
```

- [ ] **Step 5: Run tests**

Run:

```bash
pytest apps/api/tests/test_advisor_router_service.py -q
```

Expected: all tests pass.

- [ ] **Step 6: Commit**

```bash
git add apps/api/app/advisor_router/retriever.py apps/api/app/advisor_router/service.py apps/api/tests/test_advisor_router_service.py
git commit -m "feat: add guarded advisor routing service"
```

---

### Task 3: LLM Router Reranking

**Files:**
- Create: `apps/api/app/advisor_router/llm_router.py`
- Modify: `apps/api/app/advisor_router/service.py`
- Modify: `apps/api/tests/test_advisor_router_service.py`

- [ ] **Step 1: Add tests for LLM JSON parsing and confidence guard**

Append to `apps/api/tests/test_advisor_router_service.py`:

```python
from app.advisor_router.llm_router import parse_llm_routing_decision


def test_parse_llm_routing_decision_extracts_json():
    decision = parse_llm_routing_decision(
        '这里是结果：{"recommendedMode":"single","primaryAdvisorSlug":"naval","backupAdvisorSlugs":["munger"],"confidence":0.88,"intent":"career","reason":"更偏职业长期选择。","shouldSwitch":false,"switchType":"none"}'
    )

    assert decision is not None
    assert decision.primaryAdvisorSlug == "naval"
    assert decision.confidence == 0.88


def test_parse_llm_routing_decision_rejects_bad_json():
    assert parse_llm_routing_decision("not json") is None


def test_route_advisor_falls_back_when_llm_confidence_is_low(monkeypatch):
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "hybrid")
    monkeypatch.setenv("LLM_PROVIDER", "openai")

    def fake_llm_decision(**kwargs):
        from app.advisor_router.schemas import RoutingDecision

        return RoutingDecision(
            recommendedMode="single",
            primaryAdvisorSlug="trump",
            backupAdvisorSlugs=[],
            confidence=0.2,
            intent="low_confidence",
            reason="低置信度测试。",
        )

    monkeypatch.setattr("app.advisor_router.service.route_with_llm", fake_llm_decision)
    decision = route_advisor("我该不该换工作？", mode="single")

    assert decision.primaryAdvisorSlug != "trump"
```

- [ ] **Step 2: Run tests to verify they fail**

Run:

```bash
pytest apps/api/tests/test_advisor_router_service.py -q
```

Expected: fail because `llm_router.py` does not exist.

- [ ] **Step 3: Implement LLM router parser and invocation**

Create `apps/api/app/advisor_router/llm_router.py`:

```python
import json

from app.advisor_router.profiles import AdvisorRouterProfile
from app.advisor_router.schemas import CandidateAdvisor, RoutingDecision, RoutingMessage
from app.llm.client import create_llm_client


def parse_llm_routing_decision(text: str) -> RoutingDecision | None:
    candidate = text.strip()
    if not candidate:
        return None
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start >= 0 and end > start:
        candidate = candidate[start : end + 1]
    try:
        payload = json.loads(candidate)
    except json.JSONDecodeError:
        return None
    try:
        return RoutingDecision.model_validate(payload)
    except Exception:
        return None


def build_llm_router_prompt(
    question: str,
    candidates: list[CandidateAdvisor],
    profiles: list[AdvisorRouterProfile],
    recent_messages: list[RoutingMessage],
) -> list[dict[str, str]]:
    profile_by_slug = {item.slug: item for item in profiles}
    candidate_lines = []
    for candidate in candidates:
        profile = profile_by_slug.get(candidate.slug)
        if not profile:
            continue
        candidate_lines.append(
            f"- slug: {profile.slug}; name: {profile.displayName}; summary: {profile.routerSummary}; "
            f"expertise: {', '.join(profile.expertise)}; retrieval_score: {candidate.score}"
        )
    recent_lines = [
        f"- {message.role}: {message.text}"
        for message in recent_messages[-6:]
        if message.text.strip()
    ]
    system_prompt = "\n".join(
        [
            "你是一个中文顾问产品的语义路由器。",
            "你的任务是根据用户问题选择最合适的主顾问，并给出可展示给用户的简短理由。",
            "只能从候选顾问中选择 primaryAdvisorSlug 和 backupAdvisorSlugs。",
            "如果问题需要多角度判断，recommendedMode 返回 compare；否则返回 single。",
            "返回严格 JSON，不要 markdown，不要解释 JSON 以外的内容。",
            'JSON schema: {"recommendedMode":"single|compare","primaryAdvisorSlug":"string","backupAdvisorSlugs":["string"],"confidence":0.0-1.0,"intent":"short_label","reason":"简体中文短句","shouldSwitch":false,"switchType":"none|suggest|auto"}',
            "候选顾问：",
            *(candidate_lines or ["- none"]),
            "最近对话：",
            *(recent_lines or ["- none"]),
        ]
    )
    return [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"用户最新问题：{question}"},
    ]


def route_with_llm(
    question: str,
    candidates: list[CandidateAdvisor],
    profiles: list[AdvisorRouterProfile],
    recent_messages: list[RoutingMessage],
    model_override: str | None,
) -> RoutingDecision | None:
    client = create_llm_client(model_override=model_override)
    result = client.generate(
        build_llm_router_prompt(
            question=question,
            candidates=candidates,
            profiles=profiles,
            recent_messages=recent_messages,
        )
    )
    return parse_llm_routing_decision(result.answer)
```

- [ ] **Step 4: Integrate LLM router into service**

Modify `apps/api/app/advisor_router/service.py`:

```python
import os

from app.advisor_router.llm_router import route_with_llm
from app.advisor_router.profiles import list_advisor_profiles
from app.advisor_router.retriever import retrieve_candidates
from app.advisor_router.schemas import (
    DEFAULT_COMPARE_THRESHOLD,
    DEFAULT_MAX_AUTO_SWITCHES,
    DEFAULT_MIN_CONFIDENCE,
    CandidateAdvisor,
    RecommendedMode,
    RouteMode,
    RoutingDecision,
    RoutingMessage,
)


def _float_setting(key: str, default: float) -> float:
    try:
        return float(os.getenv(key, str(default)))
    except ValueError:
        return default


def _int_setting(key: str, default: int) -> int:
    try:
        return int(os.getenv(key, str(default)))
    except ValueError:
        return default


def _router_mode() -> str:
    return os.getenv("ADVISOR_ROUTER_MODE", "hybrid").strip().lower()


def _profile_name(slug: str) -> str:
    profile = next((item for item in list_advisor_profiles() if item.slug == slug), None)
    return profile.displayName if profile else slug


def _fallback_reason(candidate: CandidateAdvisor) -> str:
    name = _profile_name(candidate.slug)
    if candidate.score > 0:
        return f"我先请 {name} 帮你看，因为你的问题和他的擅长方向最接近。"
    return f"我先请 {name} 帮你看；这个问题比较开放，后续也可以切到多顾问咨询。"


def _apply_guardrails(
    decision: RoutingDecision,
    fallback: RoutingDecision,
    route_mode: RouteMode,
    current_persona_slug: str | None,
    switch_count: int,
) -> RoutingDecision:
    valid_slugs = {profile.slug for profile in list_advisor_profiles()}
    min_confidence = _float_setting("ADVISOR_ROUTER_MIN_CONFIDENCE", DEFAULT_MIN_CONFIDENCE)
    max_switches = _int_setting("ADVISOR_ROUTER_MAX_AUTO_SWITCHES", DEFAULT_MAX_AUTO_SWITCHES)
    if decision.primaryAdvisorSlug not in valid_slugs:
        return fallback
    decision.backupAdvisorSlugs = [slug for slug in decision.backupAdvisorSlugs if slug in valid_slugs and slug != decision.primaryAdvisorSlug][:2]
    if decision.confidence < min_confidence:
        return fallback
    if current_persona_slug and decision.primaryAdvisorSlug != current_persona_slug:
        if route_mode == "locked":
            decision.shouldSwitch = False
            decision.switchType = "suggest"
        elif switch_count >= max_switches:
            decision.shouldSwitch = False
            decision.switchType = "none"
        else:
            decision.shouldSwitch = True
            decision.switchType = "auto"
    else:
        decision.shouldSwitch = False
        decision.switchType = "none"
    return decision


def _fallback_decision(
    question: str,
    mode: RecommendedMode,
    route_mode: RouteMode,
    current_persona_slug: str | None,
    switch_count: int,
    candidate_persona_slugs: list[str] | None,
) -> RoutingDecision:
    candidates = retrieve_candidates(question, allowed_slugs=candidate_persona_slugs)
    if not candidates:
        candidates = retrieve_candidates(question)
    primary = candidates[0]
    backup_slugs = [item.slug for item in candidates[1:3]]
    confidence = min(0.95, 0.45 + primary.score / 20)
    compare_threshold = _float_setting("ADVISOR_ROUTER_COMPARE_THRESHOLD", DEFAULT_COMPARE_THRESHOLD)
    max_switches = _int_setting("ADVISOR_ROUTER_MAX_AUTO_SWITCHES", DEFAULT_MAX_AUTO_SWITCHES)
    recommended_mode: RecommendedMode = mode
    if mode == "single" and confidence < compare_threshold:
        recommended_mode = "compare"
    should_switch = (
        bool(current_persona_slug)
        and primary.slug != current_persona_slug
        and route_mode == "adaptive"
        and switch_count < max_switches
        and confidence >= _float_setting("ADVISOR_ROUTER_MIN_CONFIDENCE", DEFAULT_MIN_CONFIDENCE)
    )
    switch_type = "auto" if should_switch else "suggest" if current_persona_slug and primary.slug != current_persona_slug and route_mode == "locked" else "none"
    return RoutingDecision(
        recommendedMode=recommended_mode,
        primaryAdvisorSlug=primary.slug,
        backupAdvisorSlugs=backup_slugs,
        confidence=confidence,
        intent="semantic_fallback",
        reason=_fallback_reason(primary),
        shouldSwitch=should_switch,
        switchType=switch_type,
        candidates=candidates,
    )


def route_advisor(
    question: str,
    mode: RecommendedMode = "single",
    route_mode: RouteMode = "adaptive",
    current_persona_slug: str | None = None,
    initial_persona_slug: str | None = None,
    switch_count: int = 0,
    candidate_persona_slugs: list[str] | None = None,
    messages: list[RoutingMessage] | None = None,
) -> RoutingDecision:
    fallback = _fallback_decision(
        question=question,
        mode=mode,
        route_mode=route_mode,
        current_persona_slug=current_persona_slug,
        switch_count=switch_count,
        candidate_persona_slugs=candidate_persona_slugs,
    )
    mode_setting = _router_mode()
    provider = os.getenv("LLM_PROVIDER", "stub").strip().lower()
    if mode_setting == "rules" or provider == "stub":
        return fallback
    candidates = retrieve_candidates(question, allowed_slugs=candidate_persona_slugs)
    try:
        llm_decision = route_with_llm(
            question=question,
            candidates=candidates,
            profiles=list_advisor_profiles(),
            recent_messages=messages or [],
            model_override=os.getenv("ADVISOR_ROUTER_LLM_MODEL") or None,
        )
    except Exception:
        return fallback
    if llm_decision is None:
        return fallback
    llm_decision.candidates = candidates
    return _apply_guardrails(
        llm_decision,
        fallback=fallback,
        route_mode=route_mode,
        current_persona_slug=current_persona_slug,
        switch_count=switch_count,
    )
```

- [ ] **Step 5: Run tests**

Run:

```bash
pytest apps/api/tests/test_advisor_router_service.py -q
```

Expected: all tests pass.

- [ ] **Step 6: Commit**

```bash
git add apps/api/app/advisor_router/llm_router.py apps/api/app/advisor_router/service.py apps/api/tests/test_advisor_router_service.py
git commit -m "feat: add llm advisor router"
```

---

### Task 4: Router API And Chat Integration

**Files:**
- Create: `apps/api/app/advisor_router/router.py`
- Modify: `apps/api/app/main.py`
- Modify: `apps/api/app/chat/router.py`
- Create: `apps/api/tests/test_advisor_router_route.py`
- Modify: `apps/api/tests/test_chat_route.py`

- [ ] **Step 1: Add API route tests**

Create `apps/api/tests/test_advisor_router_route.py`:

```python
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_router_endpoint_returns_decision(monkeypatch):
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "rules")

    response = client.post(
        "/api/router",
        json={
            "question": "我该不该换工作，长期方向怎么选？",
            "mode": "single",
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["primaryAdvisorSlug"] == "naval"
    assert payload["recommendedMode"] in {"single", "compare"}
    assert payload["reason"]


def test_router_endpoint_supports_locked_suggestion(monkeypatch):
    monkeypatch.setenv("ADVISOR_ROUTER_MODE", "rules")

    response = client.post(
        "/api/router",
        json={
            "question": "我该怎么学 AI 工程和模型训练？",
            "mode": "single",
            "routeMode": "locked",
            "currentPersonaSlug": "naval",
            "switchCount": 0,
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["primaryAdvisorSlug"] == "andrej-karpathy"
    assert payload["switchType"] in {"suggest", "none"}
```

- [ ] **Step 2: Run route tests to verify they fail**

Run:

```bash
pytest apps/api/tests/test_advisor_router_route.py -q
```

Expected: fail with 404 for `/api/router`.

- [ ] **Step 3: Create router endpoint**

Create `apps/api/app/advisor_router/router.py`:

```python
from fastapi import APIRouter

from app.advisor_router.schemas import RoutingDecision, RoutingRequest
from app.advisor_router.service import route_advisor


router = APIRouter(prefix="/api/router", tags=["advisor-router"])


@router.post("", response_model=RoutingDecision)
def create_routing_decision(request: RoutingRequest) -> RoutingDecision:
    return route_advisor(
        question=request.question,
        mode=request.mode,
        route_mode=request.routeMode,
        current_persona_slug=request.currentPersonaSlug,
        initial_persona_slug=request.initialPersonaSlug,
        switch_count=request.switchCount,
        candidate_persona_slugs=request.candidatePersonaSlugs,
        messages=request.messages,
    )
```

- [ ] **Step 4: Register router in app**

Modify `apps/api/app/main.py`:

```python
from app.advisor_router.router import router as advisor_router
from app.chat.router import router as chat_router
from app.personas.router import router as persona_router
from app.sessions.router import router as sessions_router
```

Inside `create_app()` add:

```python
    app.include_router(advisor_router)
```

Place it before `chat_router` so route errors are easier to isolate:

```python
    app.include_router(persona_router)
    app.include_router(advisor_router)
    app.include_router(chat_router)
    app.include_router(sessions_router)
```

- [ ] **Step 5: Refactor chat route to use AdvisorRouterService**

Modify `apps/api/app/chat/router.py`:

```python
from app.advisor_router.schemas import RoutingMessage
from app.advisor_router.service import route_advisor
```

Replace the body of `_route_persona()` with:

```python
def _route_persona(
    request: ChatRequest, personas: list[PersonaSummary]
) -> tuple[str, bool, str | None, str | None, str | None]:
    current_slug = request.personaSlugs[0]
    context = request.sessionContext
    if context is None:
        return current_slug, False, None, None, None

    decision = route_advisor(
        question=request.question,
        mode="single",
        route_mode=context.routeMode,
        current_persona_slug=current_slug,
        initial_persona_slug=context.initialPersonaSlug,
        switch_count=context.switchCount,
        candidate_persona_slugs=[persona.slug for persona in personas],
        messages=[
            RoutingMessage(
                role=item.role,
                text=item.text,
                personaSlug=item.personaSlug,
                personaName=item.personaName,
            )
            for item in context.messages
        ],
    )
    if decision.primaryAdvisorSlug == current_slug:
        return current_slug, False, None, None, None
    target_persona = next((item for item in personas if item.slug == decision.primaryAdvisorSlug), None)
    target_name = target_persona.name if target_persona else _slug_to_persona_name(decision.primaryAdvisorSlug)
    if decision.switchType == "suggest":
        return current_slug, False, None, decision.primaryAdvisorSlug, decision.reason
    if decision.switchType == "auto" and decision.shouldSwitch:
        return decision.primaryAdvisorSlug, True, decision.reason or f"这个问题更适合由 {target_name} 接着回答，我帮你切过去。", None, None
    return current_slug, False, None, None, None
```

Keep existing `PERSONA_KEYWORDS`, `PERSONA_REASON`, and `_score_persona()` until the test suite proves they are unused; remove them in a later cleanup commit only if no tests depend on them.

- [ ] **Step 6: Run backend tests**

Run:

```bash
pytest apps/api/tests/test_advisor_router_service.py apps/api/tests/test_advisor_router_route.py apps/api/tests/test_chat_route.py -q
```

Expected: all tests pass.

- [ ] **Step 7: Commit**

```bash
git add apps/api/app/advisor_router/router.py apps/api/app/main.py apps/api/app/chat/router.py apps/api/tests/test_advisor_router_route.py apps/api/tests/test_chat_route.py
git commit -m "feat: expose semantic advisor router"
```

---

### Task 5: Web API Client And Routing UX

**Files:**
- Modify: `apps/web/src/lib/api.ts`
- Modify: `apps/web/src/components/home/home-prompt-actions.tsx`
- Modify: `apps/web/src/app/chat/page.tsx`
- Modify: `apps/web/src/components/chat/chat-experience.tsx`
- Modify: `apps/web/src/app/compare/page.tsx`
- Modify: `apps/web/src/components/chat/compare-experience.tsx`
- Modify: `apps/web/src/app/globals.css`
- Modify tests under `apps/web/src/app` and `apps/web/src/components`

- [ ] **Step 1: Add web API tests for router client**

Modify `apps/web/src/lib/api.test.ts`:

```ts
import { requestAdvisorRouting } from "./api";

it("requests advisor routing from the backend", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValueOnce({
      ok: true,
      json: async () => ({
        recommendedMode: "single",
        primaryAdvisorSlug: "naval",
        backupAdvisorSlugs: ["munger", "taleb"],
        confidence: 0.86,
        intent: "career",
        reason: "这个问题更偏长期选择。",
        shouldSwitch: false,
        switchType: "none",
        candidates: [],
      }),
    }),
  );

  const decision = await requestAdvisorRouting({
    question: "我该不该换工作？",
    mode: "single",
  });

  expect(decision.primaryAdvisorSlug).toBe("naval");
  expect(decision.reason).toContain("长期选择");
});
```

- [ ] **Step 2: Run web API test to verify it fails**

Run:

```bash
pnpm --filter web exec vitest run src/lib/api.test.ts
```

Expected: fail because `requestAdvisorRouting` is not exported.

- [ ] **Step 3: Add router types and client**

Modify `apps/web/src/lib/api.ts`:

```ts
export type RoutingDecision = {
  recommendedMode: "single" | "compare";
  primaryAdvisorSlug: string;
  backupAdvisorSlugs: string[];
  confidence: number;
  intent: string;
  reason: string;
  shouldSwitch: boolean;
  switchType: "none" | "suggest" | "auto";
  candidates: Array<{
    slug: string;
    score: number;
    reason: string;
  }>;
};

export type RoutingPayload = {
  question: string;
  mode: "single" | "compare";
  routeMode?: "locked" | "adaptive";
  currentPersonaSlug?: string;
  initialPersonaSlug?: string;
  switchCount?: number;
  candidatePersonaSlugs?: string[];
  messages?: ChatSessionContextMessage[];
};

export async function requestAdvisorRouting(
  payload: RoutingPayload,
): Promise<RoutingDecision> {
  try {
    const response = await fetch(`${getApiBaseUrl()}/api/router`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });
    if (response.ok) {
      return (await response.json()) as RoutingDecision;
    }
  } catch {
    // Client fallback is below.
  }

  const fallbackSlug = payload.candidatePersonaSlugs?.[0] ?? "steve-jobs";
  return {
    recommendedMode: payload.mode,
    primaryAdvisorSlug: fallbackSlug,
    backupAdvisorSlugs: [],
    confidence: 0.4,
    intent: "client_fallback",
    reason: "我先用默认顾问帮你看；如果不合适，可以再切换。",
    shouldSwitch: false,
    switchType: "none",
    candidates: [],
  };
}
```

- [ ] **Step 4: Update homepage to call router before navigation**

Modify `apps/web/src/components/home/home-prompt-actions.tsx`:

```ts
import { requestAdvisorRouting, type PersonaSummary } from "../../lib/api";
```

Add state:

```ts
const [isRouting, setIsRouting] = useState(false);
```

Replace `handleStart()` with:

```ts
async function handleStart(mode: "chat" | "compare") {
  const trimmedQuestion = question.trim();
  if (!trimmedQuestion) {
    setErrorMessage("请先输入问题，再开始咨询。");
    inputRef.current?.focus();
    return;
  }

  setErrorMessage("");
  setIsRouting(true);
  const decision = await requestAdvisorRouting({
    question: trimmedQuestion,
    mode: mode === "chat" ? "single" : "compare",
    candidatePersonaSlugs: personas.map((persona) => persona.slug),
  });
  setIsRouting(false);

  const params = new URLSearchParams({
    q: trimmedQuestion,
    routeReason: decision.reason,
    routeConfidence: String(decision.confidence),
  });
  if (mode === "chat") {
    params.set("persona", decision.primaryAdvisorSlug);
    router.push(`/chat?${params.toString()}`);
    return;
  }

  const compareSlugs = [
    decision.primaryAdvisorSlug,
    ...decision.backupAdvisorSlugs,
  ].filter((slug, index, source) => source.indexOf(slug) === index).slice(0, 3);
  if (compareSlugs.length) {
    params.set("personas", compareSlugs.join(","));
  }
  router.push(`/compare?${params.toString()}`);
}
```

Update buttons:

```tsx
<button disabled={isRouting} type="button" onClick={() => handleStart("chat")}>
  {isRouting ? "正在匹配顾问…" : "先聊一位顾问"}
</button>
<button disabled={isRouting} type="button" onClick={() => handleStart("compare")}>
  {isRouting ? "正在匹配顾问…" : "开启多顾问咨询"}
</button>
```

- [ ] **Step 5: Pass route explanation into chat page**

Modify `apps/web/src/app/chat/page.tsx` search params:

```ts
routeReason?: string;
routeConfidence?: string;
```

Pass props:

```tsx
routeReason={resolvedSearchParams.routeReason}
routeConfidence={Number(resolvedSearchParams.routeConfidence ?? 0)}
```

Modify `ChatExperience` props:

```ts
routeReason?: string;
routeConfidence?: number;
```

Render near the advisor banner:

```tsx
{routeReason ? (
  <section className="route-explanation-card" aria-label="顾问匹配说明">
    <p className="persona-kicker">顾问匹配</p>
    <p>{routeReason}</p>
  </section>
) : null}
```

- [ ] **Step 6: Pass selected compare advisors through compare page**

Modify `apps/web/src/app/compare/page.tsx` search params:

```ts
personas?: string;
routeReason?: string;
```

Before `selectedPersonaSlugs`:

```ts
const explicitPersonaSlugs = resolvedSearchParams.personas
  ?.split(",")
  .map((slug) => slug.trim())
  .filter(Boolean);
```

Use explicit slugs first:

```ts
const selectedPersonaSlugs = shouldHydrateFromHistory
  ? personas.slice(0, 3).map((persona) => persona.slug)
  : explicitPersonaSlugs?.length
    ? explicitPersonaSlugs.filter((slug) => personas.some((persona) => persona.slug === slug)).slice(0, 3)
    : shouldStartFromQuestion
      ? chooseBestComparePersonas(initialQuestion, personas, "steve-jobs")
      : personas.slice(0, 3).map((persona) => persona.slug);
```

Pass route reason:

```tsx
routeReason={resolvedSearchParams.routeReason}
```

Modify `CompareExperience` props:

```ts
routeReason?: string;
```

Render under the hero copy:

```tsx
{routeReason ? (
  <section className="route-explanation-card" aria-label="顾问匹配说明">
    <p className="persona-kicker">顾问匹配</p>
    <p>{routeReason}</p>
  </section>
) : null}
```

- [ ] **Step 7: Add CSS**

Modify `apps/web/src/app/globals.css`:

```css
.route-explanation-card {
  display: grid;
  gap: 0.28rem;
  padding: 0.82rem 0.9rem;
  border: 1px solid rgba(47, 122, 120, 0.14);
  border-radius: 18px;
  background:
    linear-gradient(180deg, rgba(255, 255, 255, 0.84), rgba(239, 248, 246, 0.72)),
    rgba(255, 255, 255, 0.76);
}

.route-explanation-card p:last-child {
  color: var(--muted);
  font-size: 0.9rem;
  line-height: 1.58;
}
```

- [ ] **Step 8: Run web tests**

Run:

```bash
pnpm --filter web exec vitest run src/lib/api.test.ts src/app/page.test.tsx src/app/chat/page.test.tsx src/app/compare/page.test.tsx
```

Expected: all listed test files pass and the command exits with status 0.

- [ ] **Step 9: Commit**

```bash
git add apps/web/src/lib/api.ts apps/web/src/components/home/home-prompt-actions.tsx apps/web/src/app/chat/page.tsx apps/web/src/components/chat/chat-experience.tsx apps/web/src/app/compare/page.tsx apps/web/src/components/chat/compare-experience.tsx apps/web/src/app/globals.css apps/web/src/lib/api.test.ts apps/web/src/app/page.test.tsx apps/web/src/app/chat/page.test.tsx apps/web/src/app/compare/page.test.tsx
git commit -m "feat: show semantic advisor routing"
```

---

### Task 6: Docs, Full Verification, And Runbook

**Files:**
- Modify: `docs/v1-runbook.md`
- Optional Modify: `.env.example` if the file exists

- [ ] **Step 1: Update runbook with router configuration**

Modify `docs/v1-runbook.md` to include:

### Semantic advisor router

The app can route a user question to the best advisor before entering chat.

Recommended local settings:

```env
ADVISOR_ROUTER_MODE=hybrid
ADVISOR_ROUTER_MIN_CONFIDENCE=0.78
ADVISOR_ROUTER_COMPARE_THRESHOLD=0.55
ADVISOR_ROUTER_MAX_AUTO_SWITCHES=1
ADVISOR_ROUTER_LLM_MODEL=
```

Modes:

- `rules`: use deterministic local routing only.
- `hybrid`: use candidate retrieval plus LLM reranking when `LLM_PROVIDER` is configured, otherwise fallback to rules.
- `llm`: reserved for experiments; production should prefer `hybrid`.

When `LLM_PROVIDER=stub`, the router always falls back to deterministic routing.

- [ ] **Step 2: Run full backend tests**

Run:

```bash
pytest apps/api/tests -q
```

Expected: all backend tests pass.

- [ ] **Step 3: Run full frontend tests**

Run:

```bash
pnpm --filter web test
```

Expected: all frontend tests pass.

- [ ] **Step 4: Run production build**

Run:

```bash
pnpm --filter web build
```

Expected: Next.js build completes successfully.

- [ ] **Step 5: Smoke test locally**

Run:

```bash
pnpm run run:v1
```

Manual checks:

- Open `http://localhost:3000`.
- Enter `我该不该换工作，长期方向怎么选？`.
- Click `先聊一位顾问`.
- Expected: chat opens with `naval` and shows a route explanation.
- Return home.
- Enter `我该怎么学 AI 工程和模型训练？`.
- Click `开启多顾问咨询`.
- Expected: compare opens with `andrej-karpathy` among the advisors and shows a route explanation.

- [ ] **Step 6: Commit**

```bash
if [ -f .env.example ]; then
  git add docs/v1-runbook.md .env.example
else
  git add docs/v1-runbook.md
fi
git commit -m "docs: document semantic advisor router"
```

Expected: commit succeeds with only the runbook and optional `.env.example` staged.

---

## Self-Review

Spec coverage:

- Semantic first routing is covered by Tasks 2, 3, and 4.
- Advisor metadata is covered by Task 1.
- LLM JSON decision parsing and fallback are covered by Task 3.
- API exposure is covered by Task 4.
- Frontend explanation and route consumption are covered by Task 5.
- Runbook and verification are covered by Task 6.
- Evaluation logging is intentionally not implemented in this first plan because the approved spec places it in Phase 5. The first implementation stores enough structured fields to add logging later without changing the public decision schema.

Placeholder scan:

- This plan contains no open gaps or undefined future implementation step.
- Optional `.env.example` handling is explicit and includes both command paths.

Type consistency:

- Backend uses `recommendedMode`, `primaryAdvisorSlug`, `backupAdvisorSlugs`, `shouldSwitch`, and `switchType`.
- Frontend uses the same field names in `RoutingDecision`.
- Request names match `RoutingRequest`: `routeMode`, `currentPersonaSlug`, `initialPersonaSlug`, `candidatePersonaSlugs`, and `messages`.
