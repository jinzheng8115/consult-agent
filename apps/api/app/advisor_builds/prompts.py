from __future__ import annotations

import json

from app.llm.schemas import ChatMessage

from .schemas import AdvisorBuildValidation

_PROMPT_RESEARCH_SUMMARY_LIMIT = 3200
_PROMPT_TEMPLATE_LIMIT = 2600
_PROMPT_EXTRACTION_LIMIT = 1800


def build_profile_messages(
    request_payload: dict[str, object],
    research_summary: str,
    research_signals: dict[str, object] | None,
    research_score: dict[str, object] | None,
    research_sources: list[dict[str, object]] | None,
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
                f"研究信号：{json.dumps(research_signals or {}, ensure_ascii=False)}\n\n"
                f"研究评分：{json.dumps(research_score or {}, ensure_ascii=False)}\n\n"
                f"已选来源：{json.dumps(selected_sources, ensure_ascii=False)}\n\n"
                "请保留用户提供的适合/不适合/分类提示，并优先吸收研究信号中的"
                "人物化线索、方法论线索与边界信息；质量较弱时要更诚实地表达不确定性，"
                "并补充用于语义路由的关键词和至少 2 个 conversationStarters。\n\n"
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
                "4. 附录里的来源要给可追溯标题与 URL/出处提示，但保持简洁。\n"
                "5. 不要输出“调研摘要”整段转储；如果需要总结，放到“研究备注”里，用 3-6 条短 bullet。"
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
                "只返回修复后的完整 markdown。"
            ),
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
