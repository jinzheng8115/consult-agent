from app.advisor_create_intake.schemas import (
    AdvisorCreateIntakeRequest,
    AdvisorCreateIntakeResponse,
)
from app.advisor_create_intake.templates import CREATE_DIRECTION_TEMPLATES


def test_intake_request_trims_optional_fields():
    payload = AdvisorCreateIntakeRequest(
        query="  我想找一个更会做投资判断的人  ",
        useCase="  帮我复盘投资选择  ",
        notes="  希望更理性  ",
    )

    assert payload.query == "我想找一个更会做投资判断的人"
    assert payload.useCase == "帮我复盘投资选择"
    assert payload.notes == "希望更理性"


def test_create_direction_templates_cover_investment_need():
    investment = next(item for item in CREATE_DIRECTION_TEMPLATES if item.key == "investment-decision")

    assert investment.name == "投资决策复盘顾问"
    assert "投资" in investment.categories
    assert "投资复盘" in investment.bestFor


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
