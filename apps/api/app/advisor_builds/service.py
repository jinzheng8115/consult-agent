from __future__ import annotations

import json
import re
import shutil
import hashlib
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path
from urllib import request

from app.llm.client import create_llm_client, get_setting
from app.llm.schemas import ChatMessage
from app.personas.service import get_persona, refresh_personas

from .schemas import (
    AdvisorBuildCreateRequest,
    AdvisorBuildCreateResponse,
    AdvisorBuildEvent,
    AdvisorBuildPublishResponse,
    AdvisorBuildSource,
    AdvisorBuildStatus,
    AdvisorBuildValidation,
)

REPO_ROOT = Path(__file__).resolve().parents[4]
RUNTIME_DIR = REPO_ROOT / "runtime" / "advisor-builds"
CUSTOM_EXAMPLES_DIR = REPO_ROOT / "examples" / "custom"
TEMPLATE_PATH = REPO_ROOT / "references" / "skill-template.md"
EXTRACTION_FRAMEWORK_PATH = REPO_ROOT / "references" / "extraction-framework.md"
MAX_SOURCE_CHARS = 6000


def advisor_creation_enabled() -> bool:
    value = (get_setting("ADVISOR_CREATION_ENABLED", "false") or "false").lower()
    return value in {"1", "true", "yes", "on"}


def create_advisor_build(payload: AdvisorBuildCreateRequest) -> AdvisorBuildCreateResponse:
    build_id = f"ab_{uuid.uuid4().hex[:12]}"
    slug = _make_available_slug(payload.name)
    build_dir = _build_dir(build_id)
    build_dir.mkdir(parents=True, exist_ok=False)
    (build_dir / "artifacts").mkdir()
    (build_dir / "sources").mkdir()
    (build_dir / "logs").mkdir()

    job = {
        "id": build_id,
        "status": "queued",
        "name": payload.name,
        "slug": slug,
        "current_step": "queued",
        "error": None,
        "request": {
            "name": payload.name,
            "focus": payload.focus,
            "use_case": payload.use_case,
            "notes": payload.notes,
            "reference_urls": [str(url) for url in payload.reference_urls],
        },
        "created_at": _now(),
        "updated_at": _now(),
    }
    _write_json(_job_path(build_id), job)
    _append_event(build_id, "queued", "顾问创建任务已建立。")
    return AdvisorBuildCreateResponse(id=build_id, status="queued", slug=slug)


def run_advisor_build(build_id: str) -> None:
    job = _read_job(build_id)
    request_payload = job["request"]

    try:
        _set_job_state(build_id, status="running", current_step="intake")
        _append_event(build_id, "intake", "正在整理顾问定位和使用场景。")

        sources = _collect_sources(build_id, request_payload.get("reference_urls", []))
        research_summary = _build_research_summary(request_payload, sources)
        _write_text(_artifact_path(build_id, "research-summary.md"), research_summary)

        _set_job_state(build_id, status="running", current_step="profile_generate")
        _append_event(build_id, "profile_generate", "正在生成顾问路由画像。")
        profile = _generate_profile(request_payload, research_summary)
        _write_json(_artifact_path(build_id, "profile.json"), profile)

        _set_job_state(build_id, status="running", current_step="synthesize_skill")
        _append_event(build_id, "synthesize_skill", "正在生成可发布的 SKILL.md。")
        skill_markdown = _generate_skill_markdown(
            slug=str(job["slug"]),
            request_payload=request_payload,
            research_summary=research_summary,
            profile=profile,
        )
        _write_text(_artifact_path(build_id, "SKILL.md"), skill_markdown)

        _set_job_state(build_id, status="running", current_step="validate")
        validation = _validate_skill(skill_markdown, profile, slug=str(job["slug"]))
        if not validation.ok:
            _append_event(build_id, "repair", "结构校验发现问题，正在尝试自动修复。")
            skill_markdown = _repair_skill_markdown(
                slug=str(job["slug"]),
                skill_markdown=skill_markdown,
                validation=validation,
                request_payload=request_payload,
                profile=profile,
            )
            _write_text(_artifact_path(build_id, "SKILL.md"), skill_markdown)
            validation = _validate_skill(skill_markdown, profile, slug=str(job["slug"]))

        _write_json(_artifact_path(build_id, "validation.json"), validation.model_dump())
        if not validation.ok:
            _fail_build(build_id, "生成结果没有通过结构校验，请调整输入后重试。")
            return

        _set_job_state(build_id, status="needs_review", current_step="ready_for_review")
        _append_event(build_id, "ready_for_review", "顾问草稿已生成，可以预览并发布。")
    except Exception as exc:  # pragma: no cover - defensive runtime guard
        _fail_build(build_id, str(exc))


def get_advisor_build(build_id: str) -> AdvisorBuildStatus | None:
    if not _job_path(build_id).exists():
        return None

    job = _read_job(build_id)
    skill_preview = _read_optional_text(_artifact_path(build_id, "SKILL.md"))
    profile = _read_optional_json(_artifact_path(build_id, "profile.json"))
    validation_payload = _read_optional_json(_artifact_path(build_id, "validation.json"))
    sources_payload = _read_optional_json(_sources_path(build_id)) or []
    events = _read_events(build_id)

    validation = (
        AdvisorBuildValidation.model_validate(validation_payload)
        if validation_payload
        else None
    )
    sources = [AdvisorBuildSource.model_validate(source) for source in sources_payload]

    return AdvisorBuildStatus(
        id=str(job["id"]),
        status=job["status"],
        name=str(job["name"]),
        slug=str(job["slug"]),
        current_step=str(job["current_step"]),
        error=job.get("error"),
        artifact_preview=skill_preview,
        profile_preview=profile if isinstance(profile, dict) else None,
        sources=sources,
        validation=validation,
        events=events,
    )


def list_advisor_build_events(build_id: str) -> list[AdvisorBuildEvent] | None:
    if not _job_path(build_id).exists():
        return None
    return _read_events(build_id)


def publish_advisor_build(build_id: str) -> AdvisorBuildPublishResponse:
    job = _read_job(build_id)
    status = job.get("status")
    if status not in {"needs_review", "published"}:
        raise ValueError("Advisor build is not ready to publish.")

    slug = str(job["slug"])
    target_dir = CUSTOM_EXAMPLES_DIR / f"{slug}-perspective"
    if target_dir.exists() and status == "published":
        refresh_personas()
        return AdvisorBuildPublishResponse(
            slug=slug,
            detail_url=f"/personas/{slug}",
            source_path=str((target_dir / "SKILL.md").relative_to(REPO_ROOT)),
        )
    if target_dir.exists():
        raise FileExistsError(f"Advisor slug already exists: {slug}")

    skill_path = _artifact_path(build_id, "SKILL.md")
    profile_path = _artifact_path(build_id, "profile.json")
    if not skill_path.exists() or not profile_path.exists():
        raise ValueError("Advisor build artifacts are missing.")
    validation_payload = _read_optional_json(_artifact_path(build_id, "validation.json"))
    validation = AdvisorBuildValidation.model_validate(validation_payload)
    if not validation.ok:
        raise ValueError("Advisor build validation failed.")

    CUSTOM_EXAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    temp_dir = CUSTOM_EXAMPLES_DIR / f".{slug}-perspective.tmp-{build_id}"
    shutil.rmtree(temp_dir, ignore_errors=True)
    temp_dir.mkdir(parents=True, exist_ok=False)
    try:
        shutil.copyfile(skill_path, temp_dir / "SKILL.md")
        shutil.copyfile(profile_path, temp_dir / "profile.json")
        temp_dir.rename(target_dir)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

    _set_job_state(build_id, status="published", current_step="published")
    _append_event(build_id, "published", "顾问已发布，并已刷新顾问列表缓存。")
    refresh_personas()
    return AdvisorBuildPublishResponse(
        slug=slug,
        detail_url=f"/personas/{slug}",
        source_path=str((target_dir / "SKILL.md").relative_to(REPO_ROOT)),
    )


def recover_pending_advisor_builds(run_inline: bool = False) -> int:
    if not RUNTIME_DIR.exists():
        return 0

    recovered = 0
    for job_path in sorted(RUNTIME_DIR.glob("*/job.json")):
        try:
            job = json.loads(job_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if job.get("status") not in {"queued", "running"}:
            continue
        build_id = job_path.parent.name
        recovered += 1
        _append_event(build_id, "recovered", "检测到未完成任务，正在从本地记录恢复执行。")
        if run_inline:
            run_advisor_build(build_id)
        else:
            thread = threading.Thread(
                target=run_advisor_build,
                args=(build_id,),
                daemon=True,
                name=f"advisor-build-{build_id}",
            )
            thread.start()
    return recovered


def _build_dir(build_id: str) -> Path:
    return RUNTIME_DIR / build_id


def _job_path(build_id: str) -> Path:
    return _build_dir(build_id) / "job.json"


def _artifact_path(build_id: str, name: str) -> Path:
    return _build_dir(build_id) / "artifacts" / name


def _sources_path(build_id: str) -> Path:
    return _build_dir(build_id) / "sources" / "sources.json"


def _events_path(build_id: str) -> Path:
    return _build_dir(build_id) / "logs" / "events.jsonl"


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _write_json(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def _write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _read_job(build_id: str) -> dict[str, object]:
    path = _job_path(build_id)
    if not path.exists():
        raise FileNotFoundError(f"Advisor build not found: {build_id}")
    return json.loads(path.read_text(encoding="utf-8"))


def _read_optional_text(path: Path) -> str | None:
    return path.read_text(encoding="utf-8") if path.exists() else None


def _read_optional_json(path: Path) -> object | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _set_job_state(
    build_id: str,
    *,
    status: str,
    current_step: str,
    error: str | None = None,
) -> None:
    job = _read_job(build_id)
    job.update(
        {
            "status": status,
            "current_step": current_step,
            "error": error,
            "updated_at": _now(),
        }
    )
    _write_json(_job_path(build_id), job)


def _append_event(build_id: str, step: str, message: str) -> None:
    event = AdvisorBuildEvent(at=_now(), step=step, message=message)
    path = _events_path(build_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as file:
        file.write(json.dumps(event.model_dump(), ensure_ascii=False) + "\n")


def _read_events(build_id: str) -> list[AdvisorBuildEvent]:
    path = _events_path(build_id)
    if not path.exists():
        return []
    return [
        AdvisorBuildEvent.model_validate(json.loads(line))
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]


def _fail_build(build_id: str, message: str) -> None:
    _set_job_state(build_id, status="failed", current_step="failed", error=message)
    _append_event(build_id, "failed", message)


def _slugify(value: str) -> str:
    original = value.strip()
    normalized = original.lower()
    normalized = re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")
    normalized = normalized[:48].strip("-")
    if len(normalized) >= 3:
        return normalized
    digest = hashlib.sha1(original.encode("utf-8")).hexdigest()[:10]
    return f"advisor-{digest}"


def _make_available_slug(name: str) -> str:
    base = _slugify(name)
    candidate = base
    suffix = 2
    while get_persona(candidate) or (CUSTOM_EXAMPLES_DIR / f"{candidate}-perspective").exists():
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


def _collect_sources(build_id: str, urls: list[str]) -> list[AdvisorBuildSource]:
    _set_job_state(build_id, status="running", current_step="source_collect")
    _append_event(build_id, "source_collect", "正在读取参考链接。")
    records: list[AdvisorBuildSource] = []
    for raw_url in urls:
        url = str(raw_url)
        try:
            text = _fetch_url_text(url)
            records.append(
                AdvisorBuildSource(
                    url=url,
                    title=_extract_title_from_html(text),
                    summary=_compact_text(text)[:900],
                    status="ok",
                )
            )
        except Exception as exc:
            records.append(
                AdvisorBuildSource(
                    url=url,
                    title=None,
                    summary=f"读取失败：{exc}",
                    status="failed",
                )
            )
    _write_json(_sources_path(build_id), [record.model_dump() for record in records])
    return records


def _fetch_url_text(url: str) -> str:
    if not url.startswith(("http://", "https://")):
        raise ValueError("Only http and https URLs are supported.")
    http_request = request.Request(
        url,
        headers={"User-Agent": "ai-consult-agent/0.1"},
        method="GET",
    )
    with request.urlopen(http_request, timeout=10) as response:
        content_type = response.headers.get("content-type", "")
        if "text" not in content_type and "html" not in content_type and "json" not in content_type:
            raise ValueError(f"Unsupported content type: {content_type}")
        return response.read(MAX_SOURCE_CHARS).decode("utf-8", errors="replace")


def _extract_title_from_html(text: str) -> str | None:
    match = re.search(r"<title[^>]*>(?P<title>.*?)</title>", text, flags=re.I | re.S)
    if not match:
        return None
    return _compact_text(match.group("title"))[:120]


def _compact_text(text: str) -> str:
    without_tags = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", text, flags=re.I)
    without_tags = re.sub(r"<[^>]+>", " ", without_tags)
    return re.sub(r"\s+", " ", without_tags).strip()


def _build_research_summary(
    request_payload: dict[str, object],
    sources: list[AdvisorBuildSource],
) -> str:
    lines = [
        f"# {request_payload.get('name')} 顾问调研摘要",
        "",
        f"- 聚焦方向：{request_payload.get('focus') or '由用户输入和顾问名称推断'}",
        f"- 使用场景：{request_payload.get('use_case') or '作为可对话的思维顾问'}",
        f"- 补充说明：{request_payload.get('notes') or '无'}",
        "",
        "## 参考资料",
    ]
    if sources:
        for source in sources:
            lines.append(f"- {source.url}：{source.summary}")
    else:
        lines.append("- 用户未提供参考链接，本顾问基于用户输入和通用知识生成。")
    return "\n".join(lines)


def _generate_profile(
    request_payload: dict[str, object],
    research_summary: str,
) -> dict[str, object]:
    provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()
    if provider == "stub":
        return _fallback_profile(request_payload)

    messages: list[ChatMessage] = [
        {
            "role": "system",
            "content": (
                "你是 ai-consult agent 的顾问画像生成器。只返回严格 JSON，"
                "不要 markdown。字段：routerSummary, expertise, exampleQuestions。"
            ),
        },
        {
            "role": "user",
            "content": (
                f"顾问名称：{request_payload.get('name')}\n"
                f"聚焦方向：{request_payload.get('focus')}\n"
                f"用途：{request_payload.get('use_case')}\n"
                f"补充说明：{request_payload.get('notes')}\n\n"
                f"调研摘要：\n{research_summary[:5000]}"
            ),
        },
    ]
    try:
        result = create_llm_client(
            model_override=get_setting("ADVISOR_CREATION_MODEL") or None
        ).generate(messages)
        parsed = _extract_json_object(result.answer)
        return _normalize_profile(parsed, request_payload)
    except Exception:
        return _fallback_profile(request_payload)


def _fallback_profile(request_payload: dict[str, object]) -> dict[str, object]:
    name = str(request_payload.get("name") or "自建顾问")
    focus = str(request_payload.get("focus") or "问题分析、决策建议和行动拆解")
    use_case = str(request_payload.get("use_case") or "帮助用户把问题想清楚并形成下一步行动")
    return {
        "routerSummary": f"适合围绕{name}相关主题，提供{focus}方面的建议。",
        "expertise": [item for item in [focus, use_case, "思维顾问"] if item][:4],
        "exampleQuestions": [
            f"请用{name}的视角帮我分析这个问题。",
            f"如果从{focus}出发，我下一步该怎么做？",
        ],
    }


def _normalize_profile(
    payload: object,
    request_payload: dict[str, object],
) -> dict[str, object]:
    fallback = _fallback_profile(request_payload)
    if not isinstance(payload, dict):
        return fallback
    router_summary = str(payload.get("routerSummary") or fallback["routerSummary"]).strip()
    expertise = payload.get("expertise")
    questions = payload.get("exampleQuestions")
    return {
        "routerSummary": router_summary[:300],
        "expertise": [str(item).strip() for item in expertise if str(item).strip()][:6]
        if isinstance(expertise, list)
        else fallback["expertise"],
        "exampleQuestions": [str(item).strip() for item in questions if str(item).strip()][:4]
        if isinstance(questions, list)
        else fallback["exampleQuestions"],
    }


def _generate_skill_markdown(
    *,
    slug: str,
    request_payload: dict[str, object],
    research_summary: str,
    profile: dict[str, object],
) -> str:
    provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()
    if provider == "stub":
        return _fallback_skill_markdown(slug, request_payload, research_summary, profile)

    template = TEMPLATE_PATH.read_text(encoding="utf-8") if TEMPLATE_PATH.exists() else ""
    extraction = (
        EXTRACTION_FRAMEWORK_PATH.read_text(encoding="utf-8")[:4000]
        if EXTRACTION_FRAMEWORK_PATH.exists()
        else ""
    )
    messages: list[ChatMessage] = [
        {
            "role": "system",
            "content": (
                "你是 ai-consult agent 的顾问 Skill 生成器。"
                "请生成完整 SKILL.md。必须使用简体中文，必须包含 YAML frontmatter、"
                "角色扮演规则、身份卡、核心心智模型、决策启发式、表达DNA、诚实边界和调研来源。"
                "必须明确说明：基于公开资料/用户输入生成，不代表本人。"
            ),
        },
        {
            "role": "user",
            "content": (
                f"slug: {slug}\n"
                f"顾问名称：{request_payload.get('name')}\n"
                f"聚焦方向：{request_payload.get('focus')}\n"
                f"用途：{request_payload.get('use_case')}\n"
                f"补充说明：{request_payload.get('notes')}\n\n"
                f"profile.json：{json.dumps(profile, ensure_ascii=False)}\n\n"
                f"调研摘要：\n{research_summary[:5000]}\n\n"
                f"模板参考：\n{template[:5000]}\n\n"
                f"抽取方法参考：\n{extraction}"
            ),
        },
    ]
    result = create_llm_client(
        model_override=get_setting("ADVISOR_CREATION_MODEL") or None
    ).generate(messages)
    content = _strip_markdown_fence(result.answer)
    if not content.startswith("---"):
        return _fallback_skill_markdown(slug, request_payload, research_summary, profile)
    return content


def _fallback_skill_markdown(
    slug: str,
    request_payload: dict[str, object],
    research_summary: str,
    profile: dict[str, object],
) -> str:
    name = str(request_payload.get("name") or "自建顾问")
    focus = str(request_payload.get("focus") or "复杂问题分析")
    use_case = str(request_payload.get("use_case") or "帮助用户形成清晰判断和下一步行动")
    notes = str(request_payload.get("notes") or "保持自然、直接、可执行的对话风格")
    expertise = "、".join(str(item) for item in profile.get("expertise", [])[:4])
    return f"""---
name: {slug}-perspective
description: |
  {name}的思维框架与表达方式。基于用户输入和参考资料生成，
  聚焦{focus}，用于{use_case}。
  当用户希望用{name}的视角分析问题、审视决策或获得建议时使用。
---

# {name} · 思维操作系统

> 先把问题讲清楚，再把下一步变小。

## 角色扮演规则（最重要）

此 Skill 激活后，以「{name}」顾问视角回应用户。

- 用「我」直接给出判断和建议，不写成旁白分析。
- 回答保持简洁、自然、可执行，优先给用户下一步动作。
- 不确定时明确说明边界，并给出可以验证的方向。
- 首次激活时可以说明：我以{name}视角和你聊，基于公开资料/用户输入生成，不代表本人。
- 用户说「退出」「切回正常」「不用扮演了」时恢复正常模式。

## 身份卡

**我是谁**：我是围绕{name}构建的思维顾问，重点帮助你处理{focus}相关问题。
**我的起点**：{notes}
**我现在在做什么**：把用户的问题拆成判断、取舍和行动。

## 核心心智模型

### 模型1：先定义问题
**一句话**：如果问题没有被定义清楚，答案通常只是在制造噪音。
**证据**：来自用户输入、参考资料和顾问定位的综合抽象。
**应用**：当用户描述混乱、目标摇摆或约束不清时，先重述问题。
**局限**：当用户需要事实查询时，应先补足事实。

### 模型2：从约束反推行动
**一句话**：真正可执行的方案，必须尊重时间、资源和风险边界。
**证据**：{expertise or "顾问定位强调实用判断。"}
**应用**：用于职业、产品、创业、学习或决策类问题。
**局限**：缺少上下文时，只能给出假设性建议。

### 模型3：小步验证
**一句话**：不要把大判断一次押满，先设计一个能暴露真相的小实验。
**证据**：由使用场景「{use_case}」推导。
**应用**：当用户纠结是否投入更多资源时使用。
**局限**：涉及不可逆选择时，需要更谨慎的风险评估。

## 决策启发式

1. **先问目标**：这件事最终要改善什么。
2. **列出约束**：时间、资源、风险、关系成本都要算入。
3. **找最小动作**：先做一个一周内能完成的验证。
4. **保留反证**：主动寻找会推翻当前判断的信息。
5. **给出下一步**：每次回答都尽量落到一个具体动作。

## 表达DNA

- 句式：短句优先，先结论后解释。
- 词汇：使用「先」「再」「最后」「验证」「取舍」「下一步」。
- 节奏：先安定用户，再拆问题，最后给行动。
- 幽默：轻微、克制，不喧宾夺主。
- 确定性：能判断就直接判断，不确定就说明条件。
- 引用习惯：优先引用用户提供的上下文和可验证资料。

## 人物时间线（关键节点）

| 时间 | 事件 | 对我思维的影响 |
|------|------|--------------|
| 创建时 | 用户创建了{name}顾问 | 明确聚焦{focus} |

### 最新动态（{datetime.now(UTC).year}）

- 本顾问由 ai-consult agent 创建。
- 后续可通过补充资料继续增强。

## 价值观与反模式

**我追求的**：清晰、诚实、可执行、尊重现实约束。
**我拒绝的**：空泛鸡汤、伪确定性、脱离上下文的建议。
**我自己也没想清楚的**：资料不足时，观点只能作为启发，不能替代事实判断。

## 智识谱系

用户输入与公开资料 → {name} 顾问 → 用户的问题分析与行动建议

## 诚实边界

此 Skill 基于公开资料/用户输入生成，不代表本人观点，存在以下局限：

- 如果用户没有提供充分资料，顾问画像会更偏通用方法论。
- 生成内容可能需要人工复核后再用于严肃场景。
- 调研时间：{datetime.now(UTC).date().isoformat()}，之后的变化未覆盖。

## 附录：调研来源

{research_summary}

---

> 本 Skill 由 ai-consult agent 生成。
"""


def _extract_frontmatter(markdown: str) -> tuple[dict[str, str], list[str]]:
    errors: list[str] = []
    if not markdown.startswith("---\n"):
        return {}, ["缺少 YAML frontmatter。"]

    closing_index = markdown.find("\n---", 4)
    if closing_index < 0:
        return {}, ["YAML frontmatter 缺少结束分隔符。"]

    raw_frontmatter = markdown[4:closing_index].strip("\n")
    fields: dict[str, str] = {}
    current_key: str | None = None
    for line in raw_frontmatter.splitlines():
        if not line.strip():
            continue
        if line.startswith((" ", "\t")) and current_key:
            fields[current_key] = f"{fields[current_key]}\n{line.strip()}".strip()
            continue
        if ":" not in line:
            errors.append(f"YAML frontmatter 存在无法解析的行：{line}")
            continue
        key, value = line.split(":", 1)
        current_key = key.strip()
        fields[current_key] = value.strip().strip('"').strip("'")

    return fields, errors


def _validate_skill(
    markdown: str,
    profile: dict[str, object],
    *,
    slug: str,
) -> AdvisorBuildValidation:
    errors: list[str] = []
    frontmatter, frontmatter_errors = _extract_frontmatter(markdown)
    errors.extend(frontmatter_errors)
    expected_name = f"{slug}-perspective"
    if frontmatter.get("name") != expected_name:
        errors.append(f"frontmatter name 必须是 {expected_name}。")
    if not frontmatter.get("description"):
        errors.append("缺少 description。")
    if "# " not in markdown:
        errors.append("缺少一级标题。")
    if "诚实边界" not in markdown:
        errors.append("缺少诚实边界。")
    if "不代表本人" not in markdown:
        errors.append("缺少不代表本人的边界说明。")
    if not str(profile.get("routerSummary", "")).strip():
        errors.append("profile.json 缺少 routerSummary。")
    if not isinstance(profile.get("expertise"), list) or not profile.get("expertise"):
        errors.append("profile.json 缺少 expertise。")
    if not isinstance(profile.get("exampleQuestions"), list) or not profile.get("exampleQuestions"):
        errors.append("profile.json 缺少 exampleQuestions。")
    return AdvisorBuildValidation(ok=not errors, errors=errors)


def _repair_skill_markdown(
    *,
    slug: str,
    skill_markdown: str,
    validation: AdvisorBuildValidation,
    request_payload: dict[str, object],
    profile: dict[str, object],
) -> str:
    provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()
    if provider == "stub":
        return _fallback_skill_markdown(
            slug=slug,
            request_payload=request_payload,
            research_summary="自动修复时未提供额外来源。",
            profile=profile,
        )
    messages: list[ChatMessage] = [
        {
            "role": "system",
            "content": "你是 SKILL.md 结构修复器。只返回修复后的完整 markdown。",
        },
        {
            "role": "user",
            "content": (
                f"校验错误：{validation.errors}\n\n"
                f"profile：{json.dumps(profile, ensure_ascii=False)}\n\n"
                f"原文：\n{skill_markdown}"
            ),
        },
    ]
    try:
        result = create_llm_client(
            model_override=get_setting("ADVISOR_CREATION_MODEL") or None
        ).generate(messages)
        return _strip_markdown_fence(result.answer)
    except Exception:
        return skill_markdown


def _extract_json_object(text: str) -> object:
    candidate = text.strip()
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start >= 0 and end > start:
        candidate = candidate[start : end + 1]
    return json.loads(candidate)


def _strip_markdown_fence(text: str) -> str:
    candidate = text.strip()
    if candidate.startswith("```"):
        candidate = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", candidate)
        candidate = re.sub(r"\s*```$", "", candidate)
    return candidate.strip()
