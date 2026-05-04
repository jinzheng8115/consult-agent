import pytest
from pydantic import ValidationError

from app.advisor_create_intake.service import create_intake
from app.advisor_create_intake.schemas import (
    AdvisorCreateCandidate,
    AdvisorCreateIntakeRequest,
    AdvisorCreateIntakeResponse,
    AdvisorCreatePrefill,
)
from app.advisor_create_intake.templates import CREATE_DIRECTION_TEMPLATES


@pytest.fixture(autouse=True)
def use_stub_provider(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "stub")


def test_intake_request_trims_optional_fields():
    payload = AdvisorCreateIntakeRequest(
        query="  我想找一个更会做投资判断的人  ",
        creationType="direction",
        useCase="  帮我复盘投资选择  ",
        notes="  希望更理性  ",
    )

    assert payload.query == "我想找一个更会做投资判断的人"
    assert payload.useCase == "帮我复盘投资选择"
    assert payload.notes == "希望更理性"


def test_create_direction_templates_cover_investment_need():
    templates_by_key = {item.key: item for item in CREATE_DIRECTION_TEMPLATES}

    assert set(templates_by_key) == {
        "investment-decision",
        "trading-discipline",
        "crypto-positioning",
        "momentum-risk-control",
        "anti-fragile-risk",
        "content-growth-chinese",
    }
    assert templates_by_key["investment-decision"].name == "投资决策复盘顾问"
    assert "投资" in templates_by_key["investment-decision"].categories
    assert "投资复盘" in templates_by_key["investment-decision"].bestFor
    assert templates_by_key["trading-discipline"].name == "交易纪律复盘顾问"
    assert templates_by_key["crypto-positioning"].name == "加密资产仓位判断顾问"
    assert templates_by_key["momentum-risk-control"].name == "趋势交易风控顾问"
    assert templates_by_key["anti-fragile-risk"].name == "反脆弱风险判断顾问"
    assert templates_by_key["content-growth-chinese"].name == "中文内容增长顾问"


def test_candidate_choice_response_requires_prefill():
    payload = AdvisorCreateIntakeResponse.model_validate(
        {
            "mode": "candidate_choice",
            "normalizedNeed": "用户需要一个投资判断顾问方向。",
            "candidates": [
                {
                    "key": "investment-decision",
                    "name": "投资决策复盘顾问",
                    "candidateType": "advisor_direction",
                    "coreLens": "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
                    "whyFit": "用户更像在找一种判断框架。",
                    "limitations": "不提供实时荐股。",
                    "prefill": {
                        "name": "投资决策复盘顾问",
                        "focus": "投资判断与风险复盘",
                        "useCase": "帮助用户复盘投资选择、识别假设和风险",
                        "categories": ["投资", "决策"],
                        "bestFor": ["投资复盘"],
                        "notBestFor": ["实时荐股"],
                        "notes": "强调赔率与风险暴露。",
                    },
                }
            ],
        }
    )

    assert payload.mode == "candidate_choice"
    assert payload.candidates[0].prefill.name == "投资决策复盘顾问"


def test_response_rejects_missing_or_malformed_prefill():
    with pytest.raises(ValidationError):
        AdvisorCreateIntakeResponse.model_validate(
            {
                "mode": "candidate_choice",
                "normalizedNeed": "用户需要一个投资判断顾问方向。",
                "candidates": [
                    {
                        "key": "investment-decision",
                        "name": "投资决策复盘顾问",
                        "candidateType": "advisor_direction",
                        "coreLens": "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
                        "whyFit": "用户更像在找一种判断框架。",
                        "limitations": "不提供实时荐股。",
                    }
                ],
            }
        )

    with pytest.raises(ValidationError):
        AdvisorCreateIntakeResponse.model_validate(
            {
                "mode": "candidate_choice",
                "normalizedNeed": "用户需要一个投资判断顾问方向。",
                "candidates": [
                    {
                        "key": "investment-decision",
                        "name": "投资决策复盘顾问",
                        "candidateType": "advisor_direction",
                        "coreLens": "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
                        "whyFit": "用户更像在找一种判断框架。",
                        "limitations": "不提供实时荐股。",
                        "prefill": {
                            "name": "",
                            "focus": "投资判断与风险复盘",
                        },
                    }
                ],
            }
        )


def test_response_enforces_mode_specific_shape():
    with pytest.raises(ValidationError):
        AdvisorCreateIntakeResponse.model_validate(
            {
                "mode": "candidate_choice",
                "normalizedNeed": "用户需要一个投资判断顾问方向。",
                "candidates": [
                    {
                        "key": "investment-decision",
                        "name": "投资决策复盘顾问",
                        "candidateType": "advisor_direction",
                        "coreLens": "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
                        "whyFit": "用户更像在找一种判断框架。",
                        "limitations": "不提供实时荐股。",
                        "prefill": {
                            "name": "投资决策复盘顾问",
                        },
                    }
                ],
                "prefill": {
                    "name": "投资决策复盘顾问",
                    "focus": "投资判断与风险复盘",
                },
            }
        )

    with pytest.raises(ValidationError):
        AdvisorCreateIntakeResponse.model_validate(
            {
                "mode": "direct_build",
                "normalizedQuery": "我要建立一个投资决策顾问",
                "normalizedNeed": "不应出现在 direct_build",
                "prefill": {
                    "name": "投资决策复盘顾问",
                    "focus": "投资判断与风险复盘",
                },
                "candidates": [
                    {
                        "key": "investment-decision",
                        "name": "投资决策复盘顾问",
                        "candidateType": "advisor_direction",
                        "coreLens": "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
                        "whyFit": "用户更像在找一种判断框架。",
                        "limitations": "不提供实时荐股。",
                        "prefill": {
                            "name": "投资决策复盘顾问",
                        },
                    }
                ],
            }
        )


def test_create_intake_returns_direct_build_for_named_person():
    result = create_intake({"query": "Jeff Cavaliere（油管健身博主）", "creationType": "persona"})

    assert result.mode == "direct_build"
    assert result.prefill is not None
    assert result.prefill.name == "Jeff Cavaliere"


def test_create_intake_treats_ascii_parenthesized_person_as_direct_build():
    result = create_intake({"query": "Jeff Cavaliere (YouTube trainer)", "creationType": "persona"})

    assert result.mode == "direct_build"
    assert result.prefill is not None
    assert result.prefill.name == "Jeff Cavaliere"


def test_create_intake_treats_hyphenated_advisor_direction_as_direct_build():
    result = create_intake({"query": "AI 增长顾问 - 面向 SaaS 产品", "creationType": "persona"})

    assert result.mode == "direct_build"
    assert result.prefill is not None
    assert result.prefill.name == "AI 增长顾问"
    assert result.prefill.useCase == "面向 SaaS 产品"


def test_create_intake_truncates_hyphenated_direction_scene_to_prefill_limit():
    long_scene = "增长策略" * 70

    result = create_intake({"query": f"AI 增长顾问 - {long_scene}", "creationType": "persona"})

    assert result.mode == "direct_build"
    assert result.prefill is not None
    assert result.prefill.name == "AI 增长顾问"
    assert len(result.prefill.useCase or "") == 240
    assert result.prefill.useCase == long_scene[:240]


@pytest.mark.parametrize(
    ("query", "expected_name"),
    [
        ("巴菲特（投资）", "巴菲特"),
        ("纳瓦尔（创业投资）", "纳瓦尔"),
    ],
)
def test_create_intake_treats_chinese_name_with_descriptor_as_direct_build(
    query, expected_name
):
    result = create_intake({"query": query, "creationType": "persona"})

    assert result.mode == "direct_build"
    assert result.prefill is not None
    assert result.prefill.name == expected_name


@pytest.mark.parametrize(
    "query",
    [
        "投资判断（偏风险）",
        "内容增长（小红书）",
    ],
)
def test_create_intake_treats_parenthesized_generic_needs_as_candidate_choice(query):
    result = create_intake({"query": query, "creationType": "direction"})

    assert result.mode == "candidate_choice"
    assert result.prefill is None
    assert len(result.candidates) >= 2


def test_persona_branch_does_not_call_candidate_generation(monkeypatch):
    def fail_generate(*args, **kwargs):
        raise AssertionError("persona intake should not generate candidates")

    monkeypatch.setattr(
        "app.advisor_create_intake.service.generate_create_intake_candidates",
        fail_generate,
    )

    result = create_intake({"query": "Jeff 投资专家", "creationType": "persona"})

    assert result.mode == "direct_build"
    assert result.prefill is not None
    assert result.prefill.name == "Jeff 投资专家"


def test_direction_branch_does_not_use_named_target_heuristics(monkeypatch):
    def fail_named_target(*args, **kwargs):
        raise AssertionError("direction intake should not use named-target heuristics")

    monkeypatch.setattr(
        "app.advisor_create_intake.service._looks_like_named_target",
        fail_named_target,
    )

    def fake_generate(query, use_case, notes, template_hints):
        return {
            "normalizedNeed": f"用户需要一个围绕“{query}”的新顾问方向。",
            "candidates": [
                AdvisorCreateCandidate(
                    key="jeff-investment-direction",
                    name="Jeff 风格投资判断顾问",
                    candidateType="advisor_direction",
                    coreLens="借助 Jeff 的表达方式组织投资判断框架。",
                    whyFit="用户更像在描述希望创建的顾问方向。",
                    limitations="不等于 Jeff 本人背书。",
                    prefill=AdvisorCreatePrefill(
                        name="Jeff 风格投资判断顾问",
                        focus="投资判断",
                        useCase="帮助用户复盘投资决策",
                        categories=["投资", "决策"],
                        bestFor=["投资复盘"],
                        notBestFor=["实时荐股"],
                        notes="强调方向而非真人 persona。",
                    ),
                )
            ],
        }

    monkeypatch.setattr(
        "app.advisor_create_intake.service.generate_create_intake_candidates",
        fake_generate,
    )

    result = create_intake({"query": "Jeff 投资专家", "creationType": "direction"})

    assert result.mode == "candidate_choice"
    assert result.prefill is None
    assert [candidate.key for candidate in result.candidates] == ["jeff-investment-direction"]


def test_same_ambiguous_query_splits_between_persona_and_direction(monkeypatch):
    def fake_generate(query, use_case, notes, template_hints):
        return {
            "normalizedNeed": f"用户需要一个围绕“{query}”的新顾问方向。",
            "candidates": [
                AdvisorCreateCandidate(
                    key="jeff-investment-direction",
                    name="Jeff 风格投资判断顾问",
                    candidateType="advisor_direction",
                    coreLens="把投资问题拆成假设、赔率和风险暴露。",
                    whyFit="这更像方向需求，不是指定真人 persona。",
                    limitations="不提供实时荐股。",
                    prefill=AdvisorCreatePrefill(
                        name="Jeff 风格投资判断顾问",
                        focus="投资判断与复盘",
                        useCase="帮助用户复盘投资决策",
                        categories=["投资", "决策"],
                        bestFor=["投资复盘"],
                        notBestFor=["实时荐股"],
                        notes="强调方向模板。",
                    ),
                )
            ],
        }

    monkeypatch.setattr(
        "app.advisor_create_intake.service.generate_create_intake_candidates",
        fake_generate,
    )

    persona_result = create_intake({"query": "Jeff 投资专家", "creationType": "persona"})
    direction_result = create_intake({"query": "Jeff 投资专家", "creationType": "direction"})

    assert persona_result.mode == "direct_build"
    assert persona_result.prefill is not None
    assert persona_result.prefill.name == "Jeff 投资专家"
    assert direction_result.mode == "candidate_choice"
    assert direction_result.prefill is None
    assert [candidate.key for candidate in direction_result.candidates] == [
        "jeff-investment-direction"
    ]


def test_create_intake_returns_candidate_choice_for_vague_need():
    result = create_intake({"query": "我想找一个更会做投资判断的人", "creationType": "direction"})

    assert result.mode == "candidate_choice"
    assert len(result.candidates) >= 2
    assert result.candidates[0].candidateRank == "primary"
    assert all(candidate.generationSource == "template_fallback" for candidate in result.candidates)
    assert all(candidate.prefill.name for candidate in result.candidates)


@pytest.mark.parametrize(
    "query",
    [
        "投资判断",
        "风险评估",
        "内容增长",
        "我想创建一个投资顾问",
    ],
)
def test_create_intake_routes_vague_or_generic_needs_to_candidate_choice(query):
    result = create_intake({"query": query, "creationType": "direction"})

    assert result.mode == "candidate_choice"
    assert result.prefill is None
    assert len(result.candidates) >= 2


def test_create_intake_prefers_llm_candidates_for_vague_need(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")

    captured: dict[str, object] = {}

    def fake_generate(query, use_case, notes, template_hints):
        captured["query"] = query
        captured["use_case"] = use_case
        captured["notes"] = notes
        captured["template_count"] = len(template_hints)
        return {
            "normalizedNeed": "用户需要一个偏投资复盘的新顾问方向。",
            "candidates": [
                AdvisorCreateCandidate(
                    key="llm-trading-discipline",
                    name="短线交易纪律复盘顾问",
                    candidateType="advisor_direction",
                    coreLens="先拆交易触发，再校准仓位、止损和执行纪律。",
                    whyFit="更贴近用户想复盘交易判断的需求。",
                    limitations="不提供实时荐股。",
                    prefill=AdvisorCreatePrefill(
                        name="短线交易纪律复盘顾问",
                        focus="交易纪律与执行纠偏",
                        useCase="帮助用户复盘交易动作并校准执行框架",
                        categories=["投资", "交易"],
                        bestFor=["交易复盘"],
                        notBestFor=["实时荐股"],
                        notes="强调纪律校准。",
                    ),
                ),
                AdvisorCreateCandidate(
                    key="llm-crypto-positioning",
                    name="加密资产仓位判断顾问",
                    candidateType="advisor_direction",
                    coreLens="围绕仓位暴露和波动承受力来判断动作。",
                    whyFit="适合作为高波动资产的备选方向。",
                    limitations="不保证收益。",
                    prefill=AdvisorCreatePrefill(
                        name="加密资产仓位判断顾问",
                        focus="加密资产仓位与节奏判断",
                        useCase="帮助用户判断加密资产仓位安排和减仓节奏",
                        categories=["投资", "加密资产"],
                        bestFor=["仓位判断"],
                        notBestFor=["实时荐股"],
                        notes="强调仓位暴露。",
                    ),
                ),
                AdvisorCreateCandidate(
                    key="llm-investment-review",
                    name="投资判断校准顾问",
                    candidateType="advisor_direction",
                    coreLens="把投资问题拆成假设、赔率和风险暴露。",
                    whyFit="适合作为更通用的判断框架备选。",
                    limitations="不提供实时荐股。",
                    prefill=AdvisorCreatePrefill(
                        name="投资判断校准顾问",
                        focus="投资判断与风险复盘",
                        useCase="帮助用户复盘投资决策并校准判断框架",
                        categories=["投资", "决策"],
                        bestFor=["投资复盘"],
                        notBestFor=["实时荐股"],
                        notes="强调假设验证。",
                    ),
                ),
            ],
        }

    monkeypatch.setattr(
        "app.advisor_create_intake.service.generate_create_intake_candidates",
        fake_generate,
    )

    result = create_intake(
        {
            "query": "我想找一个更会做投资判断的人",
            "creationType": "direction",
            "useCase": "帮我复盘最近几次投资决策",
            "notes": "希望风格理性直接",
        }
    )

    assert result.mode == "candidate_choice"
    assert result.normalizedNeed == "用户需要一个偏投资复盘的新顾问方向。"
    assert [candidate.key for candidate in result.candidates] == [
        "llm-trading-discipline",
        "llm-crypto-positioning",
        "llm-investment-review",
    ]
    assert result.candidates[0].candidateRank == "primary"
    assert [candidate.candidateRank for candidate in result.candidates] == [
        "primary",
        "alternative",
        "alternative",
    ]
    assert all(candidate.generationSource == "llm" for candidate in result.candidates)
    assert captured == {
        "query": "我想找一个更会做投资判断的人",
        "use_case": "帮我复盘最近几次投资决策",
        "notes": "希望风格理性直接",
        "template_count": len(CREATE_DIRECTION_TEMPLATES),
    }


def test_create_intake_falls_back_to_templates_when_llm_returns_none(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")

    def fake_generate(query, use_case, notes, template_hints):
        return None

    monkeypatch.setattr(
        "app.advisor_create_intake.service.generate_create_intake_candidates",
        fake_generate,
    )

    result = create_intake(
        {
            "query": "我想找一个更会做投资判断的人",
            "creationType": "direction",
            "useCase": "帮我复盘最近几次投资决策",
        }
    )

    assert result.mode == "candidate_choice"
    assert result.prefill is None
    assert len(result.candidates) == 3
    assert result.candidates[0].key != "llm-trading-discipline"


def test_create_intake_template_fallback_uses_query_aware_candidate_names():
    result = create_intake(
        {
            "query": "我总是在加密货币里追涨杀跌，想做一个顾问帮我纠偏",
            "creationType": "direction",
        }
    )

    assert result.mode == "candidate_choice"
    assert [candidate.candidateRank for candidate in result.candidates] == [
        "primary",
        "alternative",
        "alternative",
    ]
    assert all(candidate.generationSource == "template_fallback" for candidate in result.candidates)
    assert result.candidates[0].name == "追涨杀跌风险控制顾问"
    assert result.candidates[1].name == "加密资产仓位判断顾问"
    assert all(candidate.name != CREATE_DIRECTION_TEMPLATES[0].name for candidate in result.candidates[:2])
