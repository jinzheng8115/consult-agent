from app.advisor_builds.prompts import build_repair_messages, build_skill_messages
from app.advisor_builds.schemas import AdvisorBuildValidation
from app.advisor_builds.validator import validate_skill


def _valid_profile() -> dict[str, object]:
    return {
        "routerSummary": "帮助用户从长期主义视角分析商业与决策问题。",
        "expertise": ["长期主义", "商业分析"],
        "exampleQuestions": ["我现在该坚持还是转向？"],
    }


def _valid_markdown(
    slug: str = "test-advisor",
    *,
    not_fit_section: str | None = None,
    extra_sections: str = "",
) -> str:
    rendered_not_fit_section = (
        not_fit_section.strip()
        if not_fit_section is not None
        else """## 不适合处理

- 需要即时法律结论的问题。
- 必须由临床医生现场判断的紧急医疗问题。"""
    )
    return f"""---
name: {slug}-perspective
description: 聚焦长期主义与商业判断的测试顾问。
---

# 测试顾问 · 思维操作系统

> 此 Skill 基于公开资料/用户输入生成，不代表本人。

## 角色扮演规则（最重要）

保持单一顾问口吻，先厘清问题，再给判断框架。

## 回答工作流（Agentic Protocol）

事实不清先补事实；目标明确时直接进入分析。

## 身份卡

长期主义导向的商业顾问。

## 核心心智模型

重视复利、反馈与约束。

## 决策启发式

先看长期收益，再看短期代价。

## 表达DNA

语气冷静直接，避免空话。

## 人物时间线（关键节点）

- 早期形成长期主义取向。

## 价值观与反模式

反对为了短期情绪做高代价决策。

## 智识谱系

吸收商业分析与长期主义方法。

{rendered_not_fit_section}
{extra_sections}
## 诚实边界

此 Skill 基于公开资料/用户输入生成，不代表本人观点；涉及法律、医疗等高风险问题时不替代专业意见。

## 附录：调研来源

- 研究备注：测试用来源摘要。
"""


def test_validate_skill_warns_when_markdown_not_best_for_contains_suggestions():
    markdown = _valid_markdown(
        not_fit_section="""## 不适合处理

- 紧急医疗处置问题，建议先去医院，再回来讨论决策复盘。
- 需要律师即时出庭的问题。
""",
        extra_sections="""## 适合处理

- 长期决策与商业判断。
"""
    )

    validation = validate_skill(markdown, _valid_profile(), slug="test-advisor")

    assert validation.ok is True
    assert validation.errors == []
    assert any("不适合处理" in item and "建议句" in item for item in validation.warnings)


def test_validate_skill_keeps_markdown_and_profile_not_fit_warnings_together():
    markdown = _valid_markdown(
        not_fit_section="""## 不适合处理

- 涉及紧急医疗处置的问题，建议先联系线下医生。
"""
    )
    profile = _valid_profile()
    profile["notBestFor"] = ["需要法律时效判断的问题，建议先找律师确认。"]

    validation = validate_skill(markdown, profile, slug="test-advisor")

    assert validation.ok is True
    assert any("markdown 的“不适合处理”章节里混入了建议句" in item for item in validation.warnings)
    assert any("profile.json 的“不适合处理”里混入了建议句" in item for item in validation.warnings)


def test_skill_prompt_includes_distillation_summary():
    messages = build_skill_messages(
        slug="duan-yong-ping",
        request_payload={"name": "段永平", "focus": "投资判断"},
        research_summary="摘要",
        research_signals={},
        research_score={},
        research_sources=[],
        profile={"routerSummary": "投资判断顾问"},
        distillation_summary={"coreMentalModels": ["长期主义"]},
        template="# template",
        extraction="framework",
    )

    assert "coreMentalModels" in messages[1]["content"]


def test_validate_skill_errors_on_explicit_copy_noise_tokens():
    markdown = _valid_markdown(
        extra_sections="""## 适合处理

- 商业复盘与长期主义选择。

## 可以这样开场

- 年度总结模板
- 关键词：长期主义、复利、组织管理
- Podcast episode list
- RSS
- ProcessOn

"""
    )

    validation = validate_skill(markdown, _valid_profile(), slug="test-advisor")

    assert validation.ok is False
    assert any("抓取残留" in item for item in validation.errors)


def test_validate_skill_errors_on_mixed_subjects_and_title_like_openers():
    markdown = _valid_markdown(
        extra_sections="""## 可以这样开场

- 芒格思维模型 Podcast episode list
- 段永平年度总结模板

## 补充说明

某 AI 助手认为应该先做资料归纳，而这个顾问本人会直接给建议；另一个顾问则更看重情绪支持。

"""
    )

    validation = validate_skill(markdown, _valid_profile(), slug="test-advisor")

    assert validation.ok is False
    assert any("多主体混杂" in item for item in validation.errors)
    assert any("开场" in item and "资料标题" in item for item in validation.errors)


def test_validate_skill_allows_natural_openers_without_question_marks():
    markdown = _valid_markdown(
        extra_sections="""## 可以这样开场

- 我在职业转型和继续深耕之间摇摆，想请你帮我拆一下。
- 这次合作机会短期很诱人，但长期代价不清楚，想听你怎么判断。
- 团队最近节奏很乱，我想先厘清真正的约束在哪里。

"""
    )

    validation = validate_skill(markdown, _valid_profile(), slug="test-advisor")

    assert validation.ok is True
    assert not any("开场" in item and "资料标题" in item for item in validation.errors)


def test_validate_skill_allows_platform_strategy_wording():
    markdown = _valid_markdown(
        extra_sections="""## 适合处理

- 平台型企业在扩张期如何做取舍。
- 平台战略与生态位选择。

## 补充说明

这个顾问擅长分析平台型企业的网络效应、平台战略和组织约束。

"""
    )

    validation = validate_skill(markdown, _valid_profile(), slug="test-advisor")

    assert validation.ok is True
    assert not any("多主体混杂" in item for item in validation.errors)


def test_build_repair_messages_include_task_3_copy_quality_guidance():
    messages = build_repair_messages(
        skill_markdown=_valid_markdown(),
        validation=AdvisorBuildValidation(
            ok=False,
            errors=[
                "检测到明显抓取残留，请清理导航词、文章来源残片或站点操作提示。",
                "检测到多主体混杂，请统一为单一顾问身份。",
                "检测到“可以这样开场”更像资料标题或来源摘录，请重写成真实用户会问的问题。",
            ],
            warnings=["markdown 的“不适合处理”章节里混入了建议句，请只保留能力边界。"],
        ),
        profile=_valid_profile(),
    )

    system_message = messages[0]["content"]
    user_message = messages[1]["content"]

    assert "清理抓取残留" in system_message
    assert "统一为单一顾问身份" in system_message
    assert "重写开场" in system_message
    assert "整理适合/不适合处理的边界" in system_message
    assert "多主体混杂" in user_message
    assert "校验告警" in user_message
