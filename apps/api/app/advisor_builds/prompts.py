from __future__ import annotations

import json

from app.llm.schemas import ChatMessage

from .schemas import AdvisorBuildValidation

_PROMPT_RESEARCH_SUMMARY_LIMIT = 3200
_PROMPT_TEMPLATE_LIMIT = 2600
_PROMPT_EXTRACTION_LIMIT = 1800

SKILL_PROMPT_GUARDRAILS = {
    "leakage": (
        "不要把关键词串、模板名、平台名、页面导航词写进最终 SKILL.md。",
        "不要把多个主体混进同一份顾问文案，例如某 AI 助手认为、某模板建议。",
        "不要残留抓取标题或来源清单式原文片段。",
    ),
    "openers": (
        "如果写开场问题、示例提问或 conversation starters，必须像真实用户自然会发出的提问，"
        "不要把调研摘要、来源标题、关键词说明直接改写成开场问题。",
    ),
    "fit": (
        "适合咨询只能写任务类型、问题类型或决策场景，不要写来源说明、人物外评或泛泛口号。",
    ),
    "not_fit": (
        "不适合处理只能写能力边界，不能写方法论观点、替代方案或其他具体建议。",
    ),
    "uncertainty": (
        "如果资料不足，优先降低确定性，避免把弱证据包装成确定结论，不要用通用空话填满结构。",
    ),
}

SYSTEM_GUARDRAIL_GROUPS = ("leakage", "openers", "fit", "not_fit", "uncertainty")
USER_GUARDRAIL_GROUPS = ("leakage", "openers", "fit", "not_fit", "uncertainty")


def _join_guardrails(groups: tuple[str, ...], *, numbered: bool = False) -> str:
    items = [item for group in groups for item in SKILL_PROMPT_GUARDRAILS[group]]
    if not numbered:
        return "".join(items)

    return "\n".join(f"{index}. {item}" for index, item in enumerate(items, start=6))


def build_profile_messages(
    request_payload: dict[str, object],
    research_summary: str,
    research_signals: dict[str, object] | None,
    research_score: dict[str, object] | None,
    research_sources: list[dict[str, object]] | None,
    distillation_summary: dict[str, object] | None = None,
) -> list[ChatMessage]:
    selected_sources = _compact_prompt_sources(research_sources)
    return [
        {
            "role": "system",
            "content": (
                "你是 ai-consult agent 的顾问画像生成器。只返回严格 JSON，"
                "不要 markdown。字段：routerSummary, expertise, exampleQuestions, "
                "categories, bestFor, notBestFor, routingKeywords, "
                "conversationStarters。请让输出明确吸收研究信号、质量评分和适用边界。"
                "其中：conversationStarters 必须是用户会直接发出的自然中文提问；"
                "bestFor / notBestFor / routingKeywords 必须是短标签或短场景，不要写成长句、引文、时间戳、来源摘录或建议步骤。"
            ),
        },
        {
            "role": "user",
            "content": (
                f"顾问名称：{request_payload.get('name')}\n"
                f"聚焦方向：{request_payload.get('focus')}\n"
                f"用途：{request_payload.get('use_case')}\n"
                f"补充说明：{request_payload.get('notes')}\n"
                f"适合场景提示：{request_payload.get('best_for')}\n"
                f"不适合场景提示：{request_payload.get('not_best_for')}\n"
                f"分类提示：{request_payload.get('categories')}\n\n"
                f"提炼摘要：{json.dumps(distillation_summary or {}, ensure_ascii=False)}\n\n"
                f"研究信号：{json.dumps(research_signals or {}, ensure_ascii=False)}\n\n"
                f"研究评分：{json.dumps(research_score or {}, ensure_ascii=False)}\n\n"
                f"已选来源：{json.dumps(selected_sources, ensure_ascii=False)}\n\n"
                "请保留用户提供的适合/不适合/分类提示，并优先吸收研究信号中的"
                "人物化线索、方法论线索与边界信息，并结合提炼摘要里的核心心智模型与决策启发式；质量较弱时要更诚实地表达不确定性，"
                "并补充用于语义路由的关键词和至少 2 个 conversationStarters。"
                "不要把“某次访谈提到……”“00:31:25”“关键词：”“Podcast episode list”这类来源碎片直接写入字段。"
                "bestFor 只能写适合拿来咨询的问题类型或场景；"
                "notBestFor 只能写能力边界，不要写具体做法或风险管理建议。\n\n"
                f"调研摘要：\n{research_summary[:5000]}"
            ),
        },
    ]


def build_skill_messages(
    *,
    slug: str,
    request_payload: dict[str, object],
    research_summary: str,
    research_signals: dict[str, object] | None,
    research_score: dict[str, object] | None,
    research_sources: list[dict[str, object]] | None,
    profile: dict[str, object],
    distillation_summary: dict[str, object] | None = None,
    template: str,
    extraction: str,
) -> list[ChatMessage]:
    selected_sources = _compact_prompt_sources(research_sources)
    return [
        {
            "role": "system",
            "content": (
                "你是 ai-consult agent 的顾问 Skill 生成器。"
                "请生成完整 SKILL.md。必须使用简体中文，并严格参考系统内置 example 与模板的章节结构，"
                "不要另起一套目录体系。"
                "输出顺序固定为：YAML frontmatter、一级标题、引用、角色扮演规则（最重要）、"
                "回答工作流（Agentic Protocol）、身份卡、核心心智模型、决策启发式、表达DNA、"
                "人物时间线（关键节点）、价值观与反模式、智识谱系、诚实边界、附录：调研来源。"
                "如果资料不足，也必须保留这套结构，只是在内容里诚实说明不确定性。"
                "必须明确说明：基于公开资料/用户输入生成，不代表本人。"
                "附录：调研来源必须采用内置 example 风格的紧凑附录写法，优先拆成"
                "一手来源 / 二手来源 / 用户补充与系统依据 / 研究备注；"
                "不要把整段 research_summary 原样粘贴进 SKILL.md。"
                "研究质量较弱时，必须主动降低确定性并强化边界说明。"
                f"{_join_guardrails(SYSTEM_GUARDRAIL_GROUPS)}"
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
                f"提炼摘要：{json.dumps(distillation_summary or {}, ensure_ascii=False)}\n\n"
                f"研究信号：{json.dumps(research_signals or {}, ensure_ascii=False)}\n\n"
                f"研究评分：{json.dumps(research_score or {}, ensure_ascii=False)}\n\n"
                f"已选来源：{json.dumps(selected_sources, ensure_ascii=False)}\n\n"
                f"调研摘要：\n{research_summary[:_PROMPT_RESEARCH_SUMMARY_LIMIT]}\n\n"
                f"模板参考：\n{template[:_PROMPT_TEMPLATE_LIMIT]}\n\n"
                f"抽取方法参考：\n{extraction[:_PROMPT_EXTRACTION_LIMIT]}\n\n"
                "请注意：\n"
                "1. frontmatter 的 name 必须是 slug + '-perspective'。\n"
                "2. 标题风格要接近内置 example，例如“某某 · 思维操作系统”。\n"
                "3. 回答工作流要像内置 example 一样，说明什么问题先补事实、什么问题直接进入框架分析。\n"
                "4. 优先把提炼摘要里的 coreMentalModels、decisionHeuristics、voiceProfile、boundaryNotes 吸收到对应章节。\n"
                "5. 附录里的来源要给可追溯标题与 URL/出处提示，但保持简洁。\n"
                "6. 不要输出“调研摘要”整段转储；如果需要总结，放到“研究备注”里，用 3-6 条短 bullet。\n"
                f"{_join_guardrails(USER_GUARDRAIL_GROUPS, numbered=True)}"
            ),
        },
    ]


def build_repair_messages(
    *,
    skill_markdown: str,
    validation: AdvisorBuildValidation,
    profile: dict[str, object],
) -> list[ChatMessage]:
    return [
        {
            "role": "system",
            "content": (
                "你是 SKILL.md 结构修复器。"
                "修复时必须回到系统内置 example 的章节骨架："
                "角色扮演规则（最重要）→ 回答工作流（Agentic Protocol）→ 身份卡 → "
                "核心心智模型 → 决策启发式 → 表达DNA → 人物时间线（关键节点）→ "
                "价值观与反模式 → 智识谱系 → 诚实边界 → 附录：调研来源。"
                "除了补结构，还要做文案清洗：清理抓取残留，统一为单一顾问身份，"
                "处理多主体混杂，重写开场中的资料标题式、生硬提问或摘要改写句，整理适合/不适合处理的边界，"
                "确保“不适合处理”只保留能力边界，不夹带替代方案或建议句。"
                "只返回修复后的完整 markdown。"
            ),
        },
        {
            "role": "user",
            "content": (
                f"校验错误：{validation.errors}\n"
                f"校验告警：{validation.warnings}\n\n"
                f"profile：{json.dumps(profile, ensure_ascii=False)}\n\n"
                "请优先处理以下问题：\n"
                "1. 移除抓取导航词、来源残片、站点按钮文案等非顾问内容。\n"
                "2. 全文统一为同一个顾问主体，避免混入模板口吻、平台口吻或其他角色。\n"
                "3. 把不自然的开场问题重写成真实用户会说的话。\n"
                "4. 把适合/不适合处理的边界整理干净，删除建议句和替代方案。\n\n"
                f"原文：\n{skill_markdown}"
            ),
        },
    ]


def _compact_prompt_sources(
    research_sources: list[dict[str, object]] | None,
) -> list[dict[str, object]]:
    if not isinstance(research_sources, list):
        return []

    compacted: list[dict[str, object]] = []
    for source in research_sources:
        if not isinstance(source, dict):
            continue
        status = str(source.get("status") or "").strip()
        kind = str(source.get("kind") or "").strip()
        if status != "ok":
            continue
        if kind != "user_reference" and not bool(source.get("selected", True)):
            continue
        compacted.append(
            {
                "kind": kind or "web",
                "title": str(source.get("title") or source.get("url") or "").strip()[:120],
                "url": str(source.get("url") or "").strip()[:200],
                "sourceType": str(source.get("sourceType") or kind or "web").strip()[:40],
                "credibility": str(source.get("credibility") or "").strip()[:20] or None,
            }
        )
        if len(compacted) >= 5:
            break
    return compacted
