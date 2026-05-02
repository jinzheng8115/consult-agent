from __future__ import annotations

import json

from app.llm.schemas import ChatMessage

from .schemas import AdvisorBuildValidation


def build_profile_messages(
    request_payload: dict[str, object],
    research_summary: str,
) -> list[ChatMessage]:
    return [
        {
            "role": "system",
            "content": (
                "你是 ai-consult agent 的顾问画像生成器。只返回严格 JSON，"
                "不要 markdown。字段：routerSummary, expertise, exampleQuestions, "
                "categories, bestFor, notBestFor, routingKeywords, "
                "conversationStarters。"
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
                "请保留用户提供的适合/不适合/分类提示，并补充用于语义路由的关键词"
                "和至少 2 个 conversationStarters。\n\n"
                f"调研摘要：\n{research_summary[:5000]}"
            ),
        },
    ]


def build_skill_messages(
    *,
    slug: str,
    request_payload: dict[str, object],
    research_summary: str,
    profile: dict[str, object],
    template: str,
    extraction: str,
) -> list[ChatMessage]:
    return [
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


def build_repair_messages(
    *,
    skill_markdown: str,
    validation: AdvisorBuildValidation,
    profile: dict[str, object],
) -> list[ChatMessage]:
    return [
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
