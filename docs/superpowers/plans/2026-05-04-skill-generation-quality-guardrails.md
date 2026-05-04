# Skill Generation Quality Guardrails Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add prompt, sanitization, and validation guardrails so generated advisor skills stop leaking source fragments and produce cleaner conversation starters plus clearer fit/boundary lists.

**Architecture:** Keep the current `advisor_builds` workflow intact and add a narrow quality layer around it. Strengthen generation prompts at the source, insert a lightweight post-generation sanitizer before validation, then extend validation/repair so structurally valid but obviously dirty copy is warned or repaired without redesigning the build pipeline.

**Tech Stack:** FastAPI backend modules, Python utility functions, pytest

---

## File Map

- Modify: `apps/api/app/advisor_builds/prompts.py`
- Create: `apps/api/app/advisor_builds/skill_sanitizer.py`
- Modify: `apps/api/app/advisor_builds/validator.py`
- Modify: `apps/api/app/advisor_builds/workflow.py`
- Modify: `apps/api/tests/test_advisor_builds_route.py`
- Create: `apps/api/tests/test_skill_sanitizer.py`
- Create: `apps/api/tests/test_advisor_build_validator.py`

The prompt changes stay isolated in `prompts.py`. All deterministic text cleanup logic lives in a new `skill_sanitizer.py` module so it does not bloat `workflow.py`. Quality heuristics for warnings and repair triggers live in `validator.py`. Workflow integration only wires the sanitizer and repair-aware validation into the existing `synthesize_skill -> validate` path.

### Task 1: Strengthen skill-generation prompts to reject source leakage

**Files:**
- Modify: `apps/api/app/advisor_builds/prompts.py`
- Test: `apps/api/tests/test_advisor_builds_route.py`

- [ ] **Step 1: Write the failing prompt assertions first**

Add a focused unit-style test near the existing route/helper tests:

```python
from app.advisor_builds.prompts import build_skill_messages


def test_build_skill_messages_adds_copy_quality_guardrails():
    messages = build_skill_messages(
        slug="test-advisor",
        request_payload={
            "name": "Jeff Cavaliere",
            "focus": "训练规划",
            "use_case": "帮助用户建立长期训练习惯",
            "notes": "强调自然口语与边界",
        },
        research_summary="调研摘要",
        research_signals={"signatureBeliefs": ["安全优先"]},
        research_score={"warnings": []},
        research_sources=[{"title": "Athlean-X", "url": "https://example.com"}],
        profile={"bestFor": ["训练规划"], "notBestFor": ["医疗诊断"]},
        template="template",
        extraction="extraction",
    )

    system_prompt = messages[0]["content"]
    user_prompt = messages[1]["content"]

    assert "不要把关键词串、模板名、平台名、页面导航词写进最终 SKILL.md" in system_prompt
    assert "可以这样开场必须是用户真实会发出的自然提问" in system_prompt
    assert "不适合处理只能写能力边界，不能写具体建议" in system_prompt
    assert "如果资料不足，优先降低确定性" in system_prompt
    assert "不要把调研摘要、来源标题、关键词说明直接改写成开场问题" in user_prompt
```

- [ ] **Step 2: Run the targeted test to verify it fails**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py -q -k prompt_guardrails
```

Expected:

- FAIL because the current prompt text does not contain these quality guardrails.

- [ ] **Step 3: Add the new prompt constraints in `build_skill_messages()`**

Update the system/user prompt content in `apps/api/app/advisor_builds/prompts.py`:

```python
"不要把关键词串、模板名、平台名、页面导航词、抓取残留标题写进最终 SKILL.md。"
"不要把多个主体混进同一份顾问文案，例如“某模板认为”“某 AI 助手认为”。"
"“可以这样开场”必须是用户真实会发出的自然提问，不要把来源标题或关键词说明硬改成问题句。"
"“适合咨询”只能写任务类型、问题类型、决策场景。"
"“不适合处理”只能写能力边界、资质边界、实时能力边界，不能写饮食建议、训练建议或方法论观点。"
"如果资料不足，优先降低确定性，不要用通用空话填满结构。"
```

And append an explicit user-side reminder:

```python
"6. 不要把调研摘要、来源标题、关键词说明直接改写成开场问题。\n"
"7. 如果某条内容像模板名、导航词或资料标题，应丢弃而不是改写。\n"
```

- [ ] **Step 4: Re-run the targeted test**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py -q -k prompt_guardrails
```

Expected:

- PASS

- [ ] **Step 5: Commit the prompt guardrail change**

```bash
git add apps/api/app/advisor_builds/prompts.py apps/api/tests/test_advisor_builds_route.py
git commit -m "tighten skill generation prompt guardrails"
```

### Task 2: Add a deterministic skill sanitizer for noisy copy

**Files:**
- Create: `apps/api/app/advisor_builds/skill_sanitizer.py`
- Create: `apps/api/tests/test_skill_sanitizer.py`

- [ ] **Step 1: Write failing sanitizer tests first**

Create `apps/api/tests/test_skill_sanitizer.py`:

```python
from app.advisor_builds.skill_sanitizer import sanitize_skill_markdown


def test_sanitize_skill_markdown_removes_obvious_noise_fragments():
    markdown = """
## 可以这样开场

- 如果按【健身的原则和建议 // 关键词：安全 & 效果】来判断，这件事怎么办？
- 请用 ProcessOn 健身计划制定指南帮我拆解。
- 如果按安全优先来判断，我下一步该怎么练？
"""

    sanitized = sanitize_skill_markdown(markdown)

    assert "关键词：" not in sanitized
    assert "ProcessOn" not in sanitized
    assert "如果按安全优先来判断，我下一步该怎么练？" in sanitized


def test_sanitize_skill_markdown_deduplicates_similar_conversation_starters():
    markdown = """
## 可以这样开场

- 如果按安全优先来判断，这件事我该怎么推进？
- 如果按安全优先来判断，这件事我该怎么推进？
- 如果按安全优先来判断，这件事我下一步怎么做？
"""

    sanitized = sanitize_skill_markdown(markdown)

    assert sanitized.count("如果按安全优先来判断") == 1


def test_sanitize_skill_markdown_keeps_non_starter_sections_intact():
    markdown = """
## 适合咨询

- 系统化健身规划
- 动作标准纠正
"""

    sanitized = sanitize_skill_markdown(markdown)

    assert "系统化健身规划" in sanitized
    assert "动作标准纠正" in sanitized
```

- [ ] **Step 2: Run sanitizer tests to verify they fail**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_skill_sanitizer.py -q
```

Expected:

- FAIL because `skill_sanitizer.py` does not exist yet.

- [ ] **Step 3: Implement the sanitizer module**

Create `apps/api/app/advisor_builds/skill_sanitizer.py` with focused helpers:

```python
from __future__ import annotations

import re
from difflib import SequenceMatcher

_NOISE_TOKENS = (
    "关键词：",
    "年度总结模板",
    "ProcessOn",
    "Podcast episode list",
    "RSS",
    "加载中",
    "相关内容",
)

_NOISE_PATTERNS = (
    re.compile(r"【[^】]*(关键词|模板|指南)[^】]*】"),
    re.compile(r"(?:[A-Za-z]+\s*){2,}(?:模板|guide|Guide)"),
)


def sanitize_skill_markdown(markdown: str) -> str:
    lines = markdown.splitlines()
    cleaned_lines: list[str] = []
    in_starter_section = False
    seen_starters: list[str] = []

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## "):
            in_starter_section = stripped == "## 可以这样开场"
            cleaned_lines.append(line)
            continue
        if not in_starter_section:
            cleaned_lines.append(line)
            continue

        if not stripped.startswith("- "):
            cleaned_lines.append(line)
            continue

        candidate = _sanitize_bullet_text(stripped[2:])
        if not candidate:
            continue
        if _looks_like_duplicate_starter(candidate, seen_starters):
            continue
        seen_starters.append(candidate)
        cleaned_lines.append(f"- {candidate}")

    return "\n".join(cleaned_lines).strip() + "\n"


def _sanitize_bullet_text(text: str) -> str:
    candidate = text.strip()
    for token in _NOISE_TOKENS:
        if token in candidate:
            return ""
    for pattern in _NOISE_PATTERNS:
        if pattern.search(candidate):
            return ""
    if len(candidate) > 90 and ("关键词" in candidate or "模板" in candidate):
        return ""
    return re.sub(r"\s+", " ", candidate).strip()


def _looks_like_duplicate_starter(candidate: str, seen: list[str]) -> bool:
    normalized = re.sub(r"[，。！？、\\s]", "", candidate)
    for existing in seen:
        existing_normalized = re.sub(r"[，。！？、\\s]", "", existing)
        if normalized == existing_normalized:
            return True
        if SequenceMatcher(None, normalized, existing_normalized).ratio() >= 0.9:
            return True
    return False
```

- [ ] **Step 4: Run sanitizer tests until they pass**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_skill_sanitizer.py -q
```

Expected:

- PASS

- [ ] **Step 5: Commit the sanitizer**

```bash
git add apps/api/app/advisor_builds/skill_sanitizer.py apps/api/tests/test_skill_sanitizer.py
git commit -m "add skill markdown sanitizer"
```

### Task 3: Extend validator and repair triggers for copy-quality issues

**Files:**
- Modify: `apps/api/app/advisor_builds/validator.py`
- Create: `apps/api/tests/test_advisor_build_validator.py`
- Modify: `apps/api/app/advisor_builds/prompts.py`

- [ ] **Step 1: Write failing validator tests first**

Create `apps/api/tests/test_advisor_build_validator.py`:

```python
from app.advisor_builds.validator import validate_skill


def test_validate_skill_warns_when_not_best_for_looks_like_advice():
    markdown = """---
name: test-advisor-perspective
description: |
  test
---

# Test Advisor · 思维操作系统

## 角色扮演规则（最重要）
ok

## 回答工作流（Agentic Protocol）
ok

## 身份卡
ok

## 核心心智模型
ok

## 决策启发式
ok

## 表达DNA
ok

## 人物时间线（关键节点）
ok

## 价值观与反模式
ok

## 智识谱系
ok

## 诚实边界
此 Skill 基于公开资料/用户输入生成，不代表本人观点。

## 不适合处理
- 同时，要避免过多摄入高热量食物

## 附录：调研来源
ok
"""
    profile = {
        "routerSummary": "test",
        "expertise": ["训练规划"],
        "exampleQuestions": ["我该怎么练？"],
    }

    validation = validate_skill(markdown, profile, slug="test-advisor")

    assert validation.ok is True
    assert any("不适合处理" in item for item in validation.warnings)


def test_validate_skill_fails_when_copy_contains_obvious_source_noise():
    markdown = """---
name: test-advisor-perspective
description: |
  test
---

# Test Advisor · 思维操作系统

## 角色扮演规则（最重要）
ok

## 回答工作流（Agentic Protocol）
ok

## 身份卡
ok

## 核心心智模型
ok

## 决策启发式
ok

## 表达DNA
ok

## 人物时间线（关键节点）
ok

## 价值观与反模式
ok

## 智识谱系
ok

## 诚实边界
此 Skill 基于公开资料/用户输入生成，不代表本人观点。

## 可以这样开场
- 请用 ProcessOn 年度总结模板帮我分析。

## 附录：调研来源
ok
"""
    profile = {
        "routerSummary": "test",
        "expertise": ["训练规划"],
        "exampleQuestions": ["我该怎么练？"],
    }

    validation = validate_skill(markdown, profile, slug="test-advisor")

    assert validation.ok is False
    assert any("抓取残留" in item for item in validation.errors)
```

- [ ] **Step 2: Run validator tests to verify they fail**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_build_validator.py -q
```

Expected:

- FAIL because `validate_skill()` currently only checks structure and profile basics.

- [ ] **Step 3: Extend `validate_skill()` with warning/error heuristics**

Update `apps/api/app/advisor_builds/validator.py`:

```python
_COPY_NOISE_TOKENS = ("关键词：", "ProcessOn", "年度总结模板", "RSS", "Podcast episode list")
_ADVICE_LIKE_TOKENS = ("避免", "少吃", "摄入", "训练", "饮食", "热量")


def validate_skill(...):
    errors: list[str] = []
    warnings: list[str] = []
    ...
    if any(token in markdown for token in _COPY_NOISE_TOKENS):
        errors.append("文案中存在明显抓取残留，请重新修复后再发布。")
    if _section_contains_advice_like_boundary(markdown):
        warnings.append("“不适合处理”里混入了具体建议，建议改写为能力边界。")
    if _starter_section_too_noisy(markdown):
        errors.append("“可以这样开场”过于像资料标题或来源摘录，请重新修复。")
    return AdvisorBuildValidation(ok=not errors, errors=errors, warnings=warnings)
```

Add small section helpers in the same file:

```python
def _extract_section(markdown: str, title: str) -> str:
    pattern = rf"## {re.escape(title)}\n(?P<body>.*?)(?=\n## |\Z)"
    match = re.search(pattern, markdown, flags=re.S)
    return match.group("body").strip() if match else ""
```

Then strengthen `build_repair_messages()` so repair is told to fix copy quality too:

```python
"除了修结构，还要删除抓取残留、统一单一顾问身份、"
"把“可以这样开场”改写成自然提问，并把“不适合处理”改成能力边界。"
```

- [ ] **Step 4: Run validator tests until they pass**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_build_validator.py -q
```

Expected:

- PASS

- [ ] **Step 5: Commit the validator and repair guardrails**

```bash
git add apps/api/app/advisor_builds/validator.py apps/api/app/advisor_builds/prompts.py apps/api/tests/test_advisor_build_validator.py
git commit -m "add skill copy-quality validation rules"
```

### Task 4: Wire sanitizer + validator into the build workflow and verify warnings propagate

**Files:**
- Modify: `apps/api/app/advisor_builds/workflow.py`
- Modify: `apps/api/tests/test_advisor_builds_route.py`

- [ ] **Step 1: Write failing workflow regression tests first**

Add focused tests near the existing build route coverage:

```python
def test_generate_skill_markdown_output_is_sanitized_before_validation(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")

    dirty_skill = """---
name: clean-advisor-perspective
description: |
  test
---

# Clean Advisor · 思维操作系统

## 角色扮演规则（最重要）
ok

## 回答工作流（Agentic Protocol）
ok

## 身份卡
ok

## 核心心智模型
ok

## 决策启发式
ok

## 表达DNA
ok

## 人物时间线（关键节点）
ok

## 价值观与反模式
ok

## 智识谱系
ok

## 诚实边界
此 Skill 基于公开资料/用户输入生成，不代表本人观点。

## 可以这样开场
- 请用 ProcessOn 年度总结模板帮我分析。
- 如果按安全优先来判断，我下一步该怎么练？

## 附录：调研来源
ok
"""

    monkeypatch.setattr(advisor_build_workflow, "generate_profile", lambda *args, **kwargs: {
        "routerSummary": "test",
        "expertise": ["训练规划"],
        "exampleQuestions": ["我该怎么练？"],
        "qualityWarnings": [],
    })
    monkeypatch.setattr(
        advisor_build_workflow,
        "generate_skill_markdown",
        lambda **kwargs: dirty_skill,
    )

    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="Clean Advisor", focus="训练规划")
    )
    try:
        advisor_build_service.run_advisor_build(created.id)
        status = advisor_build_service.get_advisor_build(created.id)

        assert status is not None
        assert status.status == "needs_review"
        assert status.artifact_preview is not None
        assert "ProcessOn" not in status.artifact_preview
        assert "如果按安全优先来判断，我下一步该怎么练？" in status.artifact_preview
    finally:
        _clean_build_artifacts(created.id, created.slug)


def test_copy_quality_warnings_are_exposed_in_validation(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    created = advisor_build_service.create_advisor_build(
        AdvisorBuildCreateRequest(name="Boundary Advisor", focus="健身规划")
    )
    try:
        advisor_build_service.run_advisor_build(created.id)
        status = advisor_build_service.get_advisor_build(created.id)

        assert status is not None
        assert status.validation is not None
        assert isinstance(status.validation.warnings, list)
    finally:
        _clean_build_artifacts(created.id, created.slug)
```

- [ ] **Step 2: Run the targeted workflow tests to verify they fail**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py -q -k "sanitized_before_validation or copy_quality_warnings"
```

Expected:

- FAIL because the workflow does not yet sanitize generated markdown before validation.

- [ ] **Step 3: Integrate sanitizer into `synthesize_skill()` and preserve warnings**

Update `apps/api/app/advisor_builds/workflow.py`:

```python
from .skill_sanitizer import sanitize_skill_markdown

...
skill_markdown = generate_skill_markdown(...)
...
skill_markdown = sanitize_skill_markdown(skill_markdown)
...
validation = validate_skill(skill_markdown, profile, slug=context.job.slug)
```

Also make the validation warning merge additive rather than overwriting validator warnings:

```python
quality_warnings = [
    str(item).strip()
    for item in profile.get("qualityWarnings", [])
    if str(item).strip()
] if isinstance(profile.get("qualityWarnings"), list) else []

validation_warning_list = [*validation.warnings, *quality_warnings]
deduped = []
for item in validation_warning_list:
    if item and item not in deduped:
        deduped.append(item)

validation = validation.model_copy(update={"warnings": deduped})
```

- [ ] **Step 4: Run the full targeted verification suite**

Run:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_skill_sanitizer.py apps/api/tests/test_advisor_build_validator.py apps/api/tests/test_advisor_builds_route.py -q
```

Expected:

- PASS

Then run the broader regression suite:

```bash
PYTHONPATH=apps/api pytest apps/api/tests/test_advisor_builds_route.py apps/api/tests/test_llm_service.py apps/api/tests/test_advisor_create_intake_service.py -q
```

Expected:

- PASS

- [ ] **Step 5: Commit workflow integration**

```bash
git add apps/api/app/advisor_builds/workflow.py apps/api/tests/test_advisor_builds_route.py
git commit -m "sanitize generated advisor skills before validation"
```

### Task 5: Final verification and plan closeout

**Files:**
- Review only: `apps/api/app/advisor_builds/prompts.py`
- Review only: `apps/api/app/advisor_builds/skill_sanitizer.py`
- Review only: `apps/api/app/advisor_builds/validator.py`
- Review only: `apps/api/app/advisor_builds/workflow.py`

- [ ] **Step 1: Run all feature-targeted tests together**

```bash
PYTHONPATH=apps/api pytest \
  apps/api/tests/test_skill_sanitizer.py \
  apps/api/tests/test_advisor_build_validator.py \
  apps/api/tests/test_advisor_builds_route.py \
  apps/api/tests/test_llm_service.py \
  apps/api/tests/test_advisor_create_intake_service.py -q
```

Expected:

- PASS with no new failures

- [ ] **Step 2: Do a quick manual diff review**

Run:

```bash
git diff --stat HEAD~4..HEAD
git diff HEAD~4..HEAD -- apps/api/app/advisor_builds/prompts.py apps/api/app/advisor_builds/skill_sanitizer.py apps/api/app/advisor_builds/validator.py apps/api/app/advisor_builds/workflow.py
```

Expected:

- Prompt text only adds guardrails
- Sanitizer stays small and deterministic
- Validator only adds quality heuristics, not unrelated structure changes
- Workflow integration only sanitizes and merges warnings

- [ ] **Step 3: Summarize expected product changes for QA**

Verify these manual checks against a generated advisor preview:

```text
1. “可以这样开场”不再出现“关键词：”“ProcessOn”“年度总结模板”等碎片。
2. 重复开场句被折叠，不再堆出三四条近似问题。
3. “不适合处理”更像能力边界，而不是饮食/训练建议。
4. 如果仍有轻度问题，质量提醒会进入 validation.warnings / profile qualityWarnings。
```

- [ ] **Step 4: Commit any final touch-ups only if needed**

```bash
git add -A
git commit -m "polish skill generation quality guardrails"
```

Only do this step if Step 2 or Step 3 required real file changes.
