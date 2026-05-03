from __future__ import annotations

import re
from typing import Any

from app.llm.client import create_llm_client
from app.llm.schemas import ChatMessage

from .validator import extract_frontmatter, validate_skill

REQUIRED_SECTIONS = (
    "角色扮演规则（最重要）",
    "回答工作流（Agentic Protocol）",
    "身份卡",
    "核心心智模型",
    "决策启发式",
    "表达DNA",
    "人物时间线（关键节点）",
    "价值观与反模式",
    "智识谱系",
    "诚实边界",
    "附录：调研来源",
)

RUBRIC = (
    ("frontmatter", "Frontmatter 质量", 8),
    ("workflow", "工作流清晰度", 15),
    ("boundary", "边界条件覆盖", 10),
    ("checkpoints", "检查点设计", 7),
    ("specificity", "指令具体性", 15),
    ("resources", "资源整合度", 5),
    ("architecture", "整体架构", 15),
    ("grounding", "人物还原与落地感", 25),
)

SUGGESTIONS = {
    "frontmatter": "补强 description 的用途、触发词和边界说明，让 Skill 更像内置 example。",
    "workflow": "把回答路径拆成更稳定的 Step 结构，明确先补事实还是先用框架分析。",
    "boundary": "补充不适用场景、时效边界和信息不足时的诚实表达。",
    "checkpoints": "强化首次激活、退出角色、信息不足先追问等关键检查点。",
    "specificity": "减少泛化表述，增加示例、操作顺序和更具体的动作词。",
    "resources": "让附录来源更紧凑可追溯，并保留研究备注与证据分层。",
    "architecture": "进一步贴齐 example 的章节顺序与信息层级，避免骨架漂移。",
    "grounding": "增强人物语气、信念、方法论和真实使用场景，减少模板味。",
}


def evaluate_skill_markdown(
    markdown: str,
    *,
    slug: str,
    profile: dict[str, object],
) -> dict[str, Any]:
    frontmatter, frontmatter_errors = extract_frontmatter(markdown)
    section_positions = {
        section: markdown.find(section)
        for section in REQUIRED_SECTIONS
    }
    desc = str(frontmatter.get("description") or "")
    bullets = len(re.findall(r"^\s*[-*]\s+", markdown, flags=re.MULTILINE))
    numbered = len(re.findall(r"^\s*\d+\.\s+", markdown, flags=re.MULTILINE))
    tables = markdown.count("|------")
    urls = len(re.findall(r"https?://", markdown))
    step_hits = len(re.findall(r"Step\s*\d+|步骤\s*\d+", markdown))
    example_hits = len(re.findall(r"示例|例如|比如", markdown))
    must_hits = len(re.findall(r"必须|优先|先|再|不要|直接", markdown))
    model_hits = len(re.findall(r"^###\s+模型", markdown, flags=re.MULTILINE))
    heuristic_hits = len(re.findall(r"^\d+\.\s+\*\*", markdown, flags=re.MULTILINE))
    profile_name = str(profile.get("name") or "").strip()
    name_mentions = markdown.count(slug.replace("-", " "))
    if profile_name:
        name_mentions += markdown.count(profile_name)
    boundary_terms = sum(
        1 for term in ("不代表本人", "局限", "边界", "不适合", "不擅长", "不知道", "时效")
        if term in markdown
    )
    checkpoint_terms = sum(
        1
        for term in ("首次激活", "退出角色", "如果信息不足", "先追问", "需要事实的问题", "纯框架问题")
        if term in markdown
    )
    resource_terms = sum(
        1
        for term in ("一手/高可信公开来源", "二手/延伸分析来源", "用户补充与系统依据", "研究备注")
        if term in markdown
    )

    ordered_sections = 0
    last_position = -1
    for section in REQUIRED_SECTIONS:
        position = section_positions[section]
        if position > last_position >= -1 and position >= 0:
            ordered_sections += 1
            last_position = position

    raw_scores = {
        "frontmatter": min(
            10,
            (3 if not frontmatter_errors else 0)
            + (2 if frontmatter.get("name") == f"{slug}-perspective" else 0)
            + (2 if len(desc) >= 60 else 0)
            + (2 if any(term in desc for term in ("用途", "当用户提到", "视角", "触发")) else 0)
            + (1 if len(desc) <= 1024 else 0),
        ),
        "workflow": min(
            10,
            (2 if "回答工作流（Agentic Protocol）" in markdown else 0)
            + min(4, step_hits * 2)
            + (2 if tables > 0 else 0)
            + (2 if all(term in markdown for term in ("需要事实的问题", "纯框架问题")) else 0),
        ),
        "boundary": min(
            10,
            (3 if "诚实边界" in markdown else 0)
            + (2 if "不代表本人" in markdown else 0)
            + min(3, boundary_terms)
            + (2 if isinstance(profile.get("notBestFor"), list) and profile.get("notBestFor") else 0),
        ),
        "checkpoints": min(
            10,
            (2 if "角色扮演规则（最重要）" in markdown else 0)
            + min(5, checkpoint_terms)
            + (1 if "免责声明只在首次激活时说一次" in markdown or "免责声明仅首次激活时说一次" in markdown else 0)
            + (2 if "退出角色" in markdown else 0),
        ),
        "specificity": min(
            10,
            min(3, bullets // 4)
            + min(2, numbered // 3)
            + min(2, example_hits)
            + min(3, must_hits // 6),
        ),
        "resources": min(
            10,
            min(4, resource_terms * 2)
            + min(3, urls)
            + (3 if "附录：调研来源" in markdown else 0),
        ),
        "architecture": min(
            10,
            round((ordered_sections / len(REQUIRED_SECTIONS)) * 8)
            + (2 if markdown.strip().startswith("---") and "# " in markdown else 0),
        ),
        "grounding": min(
            10,
            (2 if "身份卡" in markdown else 0)
            + min(3, model_hits)
            + min(2, heuristic_hits // 3)
            + (1 if "表达DNA" in markdown else 0)
            + (1 if "人物时间线（关键节点）" in markdown else 0)
            + (1 if name_mentions > 0 else 0),
        ),
    }

    dimensions: list[dict[str, Any]] = []
    total_score = 0.0
    for key, label, weight in RUBRIC:
        raw_score = raw_scores[key]
        weighted_score = round((raw_score * weight) / 10, 1)
        total_score += weighted_score
        dimensions.append(
            {
                "key": key,
                "label": label,
                "weight": weight,
                "rawScore": raw_score,
                "weightedScore": weighted_score,
                "suggestion": SUGGESTIONS[key],
            }
        )

    weakest = sorted(
        dimensions,
        key=lambda item: (item["rawScore"], item["weight"]),
    )[:3]

    return {
        "mode": "darwin_lite_static",
        "overallScore": int(round(total_score)),
        "dimensions": dimensions,
        "weakestDimensions": [
            {
                "key": item["key"],
                "label": item["label"],
                "rawScore": item["rawScore"],
                "suggestion": item["suggestion"],
            }
            for item in weakest
        ],
    }


def optimize_skill_markdown(
    *,
    skill_markdown: str,
    slug: str,
    request_payload: dict[str, object],
    profile: dict[str, object],
    research_summary: str,
    research_signals: dict[str, object] | None,
    research_score: dict[str, object] | None,
    research_sources: list[dict[str, object]] | None,
    baseline_report: dict[str, Any],
    model_override: str | None = None,
) -> tuple[str, dict[str, Any]]:
    client = create_llm_client(model_override=model_override)
    result = client.generate(
        build_darwin_lite_messages(
            skill_markdown=skill_markdown,
            slug=slug,
            request_payload=request_payload,
            profile=profile,
            research_summary=research_summary,
            research_signals=research_signals,
            research_score=research_score,
            research_sources=research_sources,
            baseline_report=baseline_report,
        )
    )
    candidate = strip_markdown_fence(result.answer)
    if not candidate.startswith("---"):
        return skill_markdown, {
            "applied": False,
            "reason": "optimizer_returned_invalid_markdown",
            "before": baseline_report,
        }

    candidate_report = evaluate_skill_markdown(candidate, slug=slug, profile=profile)
    validation = validate_skill(candidate, profile, slug=slug)
    if not validation.ok:
        return skill_markdown, {
            "applied": False,
            "reason": "optimizer_validation_failed",
            "before": baseline_report,
            "after": candidate_report,
            "errors": validation.errors,
        }

    if candidate_report["overallScore"] <= baseline_report["overallScore"]:
        return skill_markdown, {
            "applied": False,
            "reason": "score_not_improved",
            "before": baseline_report,
            "after": candidate_report,
        }

    return candidate, {
        "applied": True,
        "reason": "score_improved",
        "before": baseline_report,
        "after": candidate_report,
    }


def build_darwin_lite_messages(
    *,
    skill_markdown: str,
    slug: str,
    request_payload: dict[str, object],
    profile: dict[str, object],
    research_summary: str,
    research_signals: dict[str, object] | None,
    research_score: dict[str, object] | None,
    research_sources: list[dict[str, object]] | None,
    baseline_report: dict[str, Any],
) -> list[ChatMessage]:
    weak_dimensions = baseline_report.get("weakestDimensions", [])
    weak_summary = "\n".join(
        f"- {item.get('label')}（{item.get('rawScore')}/10）：{item.get('suggestion')}"
        for item in weak_dimensions
        if isinstance(item, dict)
    )
    return [
        {
            "role": "system",
            "content": (
                "你是 ai-consult agent 的 Darwin Lite Skill 优化器。"
                "你的任务不是重写主题，而是在保留系统内置 example 骨架的前提下，"
                "把一个已生成的顾问 Skill 改得更像真人顾问、更像 example、也更可执行。"
                "你必须保留相同 frontmatter name、相同一级标题方向、相同章节骨架、"
                "相同的“基于公开资料/用户输入生成，不代表本人”边界。"
                "不要删掉来源附录，只能压缩冗余、增强角色规则、流程和方法论。"
                "只返回完整 markdown，不要解释。"
            ),
        },
        {
            "role": "user",
            "content": (
                f"slug: {slug}\n"
                f"顾问名称：{request_payload.get('name')}\n"
                f"profile：{profile}\n"
                f"研究信号：{research_signals or {}}\n"
                f"研究评分：{research_score or {}}\n"
                f"来源概览：{research_sources or []}\n\n"
                f"Darwin Lite 当前静态评分：{baseline_report.get('overallScore')}/100\n"
                "当前最低分项：\n"
                f"{weak_summary or '- 暂无'}\n\n"
                "优化要求：\n"
                "1. 角色扮演规则要更像真人顾问，而不是通用助手。\n"
                "2. 回答工作流要更明确区分：什么时候先补事实，什么时候直接进入框架分析。\n"
                "3. 核心心智模型、决策启发式、表达DNA 要更贴近人物特征与研究信号。\n"
                "4. 诚实边界要保留，但不要把整篇写成免责声明。\n"
                "5. 保留可追溯来源附录，不要把调研摘要整段贴回去。\n"
                "6. 不要发明不存在的事实；资料不足时，用更诚实但不空泛的写法。\n\n"
                f"调研摘要：\n{research_summary[:2400]}\n\n"
                f"当前 Skill：\n{skill_markdown}"
            ),
        },
    ]


def strip_markdown_fence(text: str) -> str:
    candidate = text.strip()
    if candidate.startswith("```"):
        candidate = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", candidate)
        candidate = re.sub(r"\s*```$", "", candidate)
    return candidate.strip()
