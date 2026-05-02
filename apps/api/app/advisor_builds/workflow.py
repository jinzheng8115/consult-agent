from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from urllib import request

from app.agent_runtime.artifacts import ArtifactStore
from app.agent_runtime.schemas import RuntimeContext, RuntimeStep
from app.llm.client import create_llm_client, get_setting

from .prompts import build_profile_messages, build_repair_messages, build_skill_messages
from .schemas import AdvisorBuildSource, AdvisorBuildValidation
from .validator import validate_skill


MAX_SOURCE_CHARS = 6000


def create_advisor_build_steps(
    *,
    store: ArtifactStore,
    template_path: Path,
    extraction_framework_path: Path,
    max_source_chars: int = MAX_SOURCE_CHARS,
) -> list[RuntimeStep]:
    workflow = AdvisorBuildWorkflow(
        store=store,
        template_path=template_path,
        extraction_framework_path=extraction_framework_path,
        max_source_chars=max_source_chars,
    )
    return [
        RuntimeStep(name="intake", handler=workflow.intake),
        RuntimeStep(name="profile_generate", handler=workflow.profile_generate),
        RuntimeStep(name="synthesize_skill", handler=workflow.synthesize_skill),
        RuntimeStep(name="validate", handler=workflow.validate),
    ]


class AdvisorBuildWorkflow:
    def __init__(
        self,
        *,
        store: ArtifactStore,
        template_path: Path,
        extraction_framework_path: Path,
        max_source_chars: int,
    ) -> None:
        self.store = store
        self.template_path = template_path
        self.extraction_framework_path = extraction_framework_path
        self.max_source_chars = max_source_chars

    def intake(self, context: RuntimeContext) -> None:
        self.store.append_event(
            context.build_id,
            "intake",
            "正在整理顾问定位和使用场景。",
        )
        sources = self._collect_sources(
            context.build_id,
            context.job.request.get("reference_urls", []),
        )
        research_summary = build_research_summary(context.job.request, sources)
        self.store.write_artifact_text(
            context.build_id,
            "research-summary.md",
            research_summary,
        )

    def profile_generate(self, context: RuntimeContext) -> None:
        self.store.append_event(
            context.build_id,
            "profile_generate",
            "正在生成顾问路由画像。",
        )
        research_summary = self.store.read_artifact_text(
            context.build_id,
            "research-summary.md",
        ) or ""
        profile = generate_profile(context.job.request, research_summary)
        self.store.write_artifact_json(context.build_id, "profile.json", profile)

    def synthesize_skill(self, context: RuntimeContext) -> None:
        self.store.append_event(
            context.build_id,
            "synthesize_skill",
            "正在生成可发布的 SKILL.md。",
        )
        research_summary = self.store.read_artifact_text(
            context.build_id,
            "research-summary.md",
        ) or ""
        profile = self.store.read_artifact_json(context.build_id, "profile.json") or {}
        skill_markdown = generate_skill_markdown(
            slug=context.job.slug,
            request_payload=context.job.request,
            research_summary=research_summary,
            profile=profile,
            template_path=self.template_path,
            extraction_framework_path=self.extraction_framework_path,
        )
        self.store.write_artifact_text(context.build_id, "SKILL.md", skill_markdown)

    def validate(self, context: RuntimeContext) -> None:
        profile = self.store.read_artifact_json(context.build_id, "profile.json") or {}
        skill_markdown = self.store.read_artifact_text(context.build_id, "SKILL.md") or ""
        validation = validate_skill(skill_markdown, profile, slug=context.job.slug)
        if not validation.ok:
            self.store.append_event(
                context.build_id,
                "repair",
                "结构校验发现问题，正在尝试自动修复。",
            )
            skill_markdown = repair_skill_markdown(
                slug=context.job.slug,
                skill_markdown=skill_markdown,
                validation=validation,
                request_payload=context.job.request,
                profile=profile,
            )
            self.store.write_artifact_text(context.build_id, "SKILL.md", skill_markdown)
            validation = validate_skill(skill_markdown, profile, slug=context.job.slug)

        self.store.write_artifact_json(
            context.build_id,
            "validation.json",
            validation.model_dump(),
        )
        if not validation.ok:
            self.store.set_job_state(
                context.build_id,
                status="failed",
                current_step="failed",
                error="生成结果没有通过结构校验，请调整输入后重试。",
            )
            self.store.append_event(
                context.build_id,
                "failed",
                "生成结果没有通过结构校验，请调整输入后重试。",
            )
            return

        self.store.set_job_state(
            context.build_id,
            status="needs_review",
            current_step="ready_for_review",
        )
        self.store.append_event(
            context.build_id,
            "ready_for_review",
            "顾问草稿已生成，可以预览并发布。",
        )

    def _collect_sources(
        self,
        build_id: str,
        urls: object,
    ) -> list[AdvisorBuildSource]:
        self.store.set_job_state(
            build_id,
            status="running",
            current_step="source_collect",
        )
        self.store.append_event(build_id, "source_collect", "正在读取参考链接。")
        records: list[AdvisorBuildSource] = []
        url_values = urls if isinstance(urls, list) else []
        for raw_url in url_values:
            url = str(raw_url)
            try:
                text = fetch_url_text(url, max_source_chars=self.max_source_chars)
                records.append(
                    AdvisorBuildSource(
                        url=url,
                        title=extract_title_from_html(text),
                        summary=compact_text(text)[:900],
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
        self.store.write_sources(
            build_id,
            [record.model_dump() for record in records],
        )
        return records


def fetch_url_text(url: str, *, max_source_chars: int = MAX_SOURCE_CHARS) -> str:
    if not url.startswith(("http://", "https://")):
        raise ValueError("Only http and https URLs are supported.")
    http_request = request.Request(
        url,
        headers={"User-Agent": "ai-consult-agent/0.1"},
        method="GET",
    )
    with request.urlopen(http_request, timeout=10) as response:
        content_type = response.headers.get("content-type", "")
        if (
            "text" not in content_type
            and "html" not in content_type
            and "json" not in content_type
        ):
            raise ValueError(f"Unsupported content type: {content_type}")
        return response.read(max_source_chars).decode("utf-8", errors="replace")


def extract_title_from_html(text: str) -> str | None:
    match = re.search(r"<title[^>]*>(?P<title>.*?)</title>", text, flags=re.I | re.S)
    if not match:
        return None
    return compact_text(match.group("title"))[:120]


def compact_text(text: str) -> str:
    without_tags = re.sub(
        r"<script[\s\S]*?</script>|<style[\s\S]*?</style>",
        " ",
        text,
        flags=re.I,
    )
    without_tags = re.sub(r"<[^>]+>", " ", without_tags)
    return re.sub(r"\s+", " ", without_tags).strip()


def build_research_summary(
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


def fallback_profile(request_payload: dict[str, object]) -> dict[str, object]:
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


def normalize_profile(
    payload: object,
    request_payload: dict[str, object],
) -> dict[str, object]:
    fallback = fallback_profile(request_payload)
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
        "exampleQuestions": [
            str(item).strip() for item in questions if str(item).strip()
        ][:4]
        if isinstance(questions, list)
        else fallback["exampleQuestions"],
    }


def generate_skill_markdown(
    *,
    slug: str,
    request_payload: dict[str, object],
    research_summary: str,
    profile: dict[str, object],
    template_path: Path,
    extraction_framework_path: Path,
) -> str:
    provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()
    if provider == "stub":
        return fallback_skill_markdown(slug, request_payload, research_summary, profile)

    template = template_path.read_text(encoding="utf-8") if template_path.exists() else ""
    extraction = (
        extraction_framework_path.read_text(encoding="utf-8")[:4000]
        if extraction_framework_path.exists()
        else ""
    )
    result = create_llm_client(
        model_override=get_setting("ADVISOR_CREATION_MODEL") or None
    ).generate(
        build_skill_messages(
            slug=slug,
            request_payload=request_payload,
            research_summary=research_summary,
            profile=profile,
            template=template,
            extraction=extraction,
        )
    )
    content = strip_markdown_fence(result.answer)
    if not content.startswith("---"):
        return fallback_skill_markdown(slug, request_payload, research_summary, profile)
    return content


def fallback_skill_markdown(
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


def repair_skill_markdown(
    *,
    slug: str,
    skill_markdown: str,
    validation: AdvisorBuildValidation,
    request_payload: dict[str, object],
    profile: dict[str, object],
) -> str:
    provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()
    if provider == "stub":
        return fallback_skill_markdown(
            slug=slug,
            request_payload=request_payload,
            research_summary="自动修复时未提供额外来源。",
            profile=profile,
        )
    try:
        result = create_llm_client(
            model_override=get_setting("ADVISOR_CREATION_MODEL") or None
        ).generate(
            build_repair_messages(
                skill_markdown=skill_markdown,
                validation=validation,
                profile=profile,
            )
        )
        return strip_markdown_fence(result.answer)
    except Exception:
        return skill_markdown


def extract_json_object(text: str) -> object:
    candidate = text.strip()
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start >= 0 and end > start:
        candidate = candidate[start : end + 1]
    return json.loads(candidate)


def strip_markdown_fence(text: str) -> str:
    candidate = text.strip()
    if candidate.startswith("```"):
        candidate = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", candidate)
        candidate = re.sub(r"\s*```$", "", candidate)
    return candidate.strip()
