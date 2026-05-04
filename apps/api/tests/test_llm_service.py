from app.llm.service import (
    build_chat_messages,
    build_create_intake_messages,
    generate_create_intake_candidates,
    parse_create_intake_candidates,
)
from app.llm.schemas import LlmResult, LlmUsage


def test_build_chat_messages_includes_persona_and_user_question():
    messages = build_chat_messages(
        persona_name="Steve Jobs",
        persona_summary="Sharp product judgment.",
        question="How should I simplify this product?",
        retrieval_summary=None,
    )

    assert messages[0]["role"] == "system"
    assert "Steve Jobs" in messages[0]["content"]
    assert messages[-1] == {
        "role": "user",
        "content": "How should I simplify this product?",
    }


def test_build_create_intake_messages_include_use_case_and_template_hints():
    messages = build_create_intake_messages(
        query="我想找一个更会做投资判断的人",
        use_case="帮我复盘最近几次投资决策",
        notes="希望风格理性直接",
        template_hints=[
            {
                "key": "investment-decision",
                "name": "投资决策复盘顾问",
                "candidateType": "advisor_direction",
                "coreLens": "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
                "focus": "投资判断与风险复盘",
                "useCase": "帮助用户复盘投资选择、识别假设和风险",
                "categories": ["投资", "决策"],
                "bestFor": ["投资复盘"],
                "notBestFor": ["实时荐股"],
                "notes": "强调赔率、假设验证和风险暴露。",
            }
        ],
    )

    assert messages[0]["role"] == "system"
    assert "帮我复盘最近几次投资决策" in messages[0]["content"]
    assert "投资决策复盘顾问" in messages[0]["content"]
    assert "强调赔率、假设验证和风险暴露。" in messages[0]["content"]
    assert "Return exactly 3 candidates: 1 primary candidate first, then 2 alternative candidates." in messages[0]["content"]
    assert "Rank them by fit in array order so the first item is the strongest match." in messages[0]["content"]
    assert "Treat template hints as semantic skeletons, not final display names to repeat blindly." in messages[0]["content"]
    assert "Avoid copying fixed template names when a more query-specific Chinese candidate name would fit better." in messages[0]["content"]
    assert messages[-1] == {
        "role": "user",
        "content": "用户原始需求：我想找一个更会做投资判断的人\n补充使用场景：帮我复盘最近几次投资决策\n补充备注：希望风格理性直接",
    }


def test_parse_create_intake_candidates_rejects_invalid_payload():
    invalid = """
    {
      "normalizedNeed": "用户需要一个投资判断顾问方向。",
      "candidates": [
        {
          "key": "investment-decision",
          "name": "投资决策复盘顾问",
          "candidateType": "advisor_direction",
          "coreLens": "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
          "whyFit": "用户想要一套判断框架。",
          "limitations": "不提供实时荐股。"
        }
      ]
    }
    """

    assert parse_create_intake_candidates(invalid) is None


def test_parse_create_intake_candidates_rejects_semantically_empty_candidate():
    invalid = """
    {
      "normalizedNeed": "用户需要一个投资判断顾问方向。",
      "candidates": [
        {
          "key": "",
          "name": "   ",
          "candidateType": "advisor_direction",
          "coreLens": "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
          "whyFit": "用户想要一套判断框架。",
          "limitations": "不提供实时荐股。",
          "prefill": {
            "name": "投资决策复盘顾问",
            "focus": "投资判断与风险复盘",
            "useCase": "帮助用户复盘投资选择、识别假设和风险",
            "categories": ["投资", "决策"],
            "bestFor": ["投资复盘"],
            "notBestFor": ["实时荐股"],
            "notes": "强调赔率、假设验证和风险暴露。"
          }
        }
      ]
    }
    """

    assert parse_create_intake_candidates(invalid) is None


def test_parse_create_intake_candidates_rejects_blank_prefill_name():
    invalid = """
    {
      "normalizedNeed": "用户需要一个投资判断顾问方向。",
      "candidates": [
        {
          "key": "investment-decision",
          "name": "投资决策复盘顾问",
          "candidateType": "advisor_direction",
          "coreLens": "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
          "whyFit": "用户想要一套判断框架。",
          "limitations": "不提供实时荐股。",
          "prefill": {
            "name": "   ",
            "focus": "投资判断与风险复盘",
            "useCase": "帮助用户复盘投资选择、识别假设和风险",
            "categories": ["投资", "决策"],
            "bestFor": ["投资复盘"],
            "notBestFor": ["实时荐股"],
            "notes": "强调赔率、假设验证和风险暴露。"
          }
        }
      ]
    }
    """

    assert parse_create_intake_candidates(invalid) is None


def test_generate_create_intake_candidates_uses_model_override(monkeypatch):
    captured: dict[str, object] = {}

    class FakeClient:
        def generate(self, messages):
            captured["messages"] = messages
            return LlmResult(
                model="test-intake-model",
                answer="""
                {
                  "normalizedNeed": "用户需要一个投资判断顾问方向。",
                  "candidates": [
                    {
                      "key": "trading-discipline",
                      "name": "交易纪律复盘顾问",
                      "candidateType": "advisor_direction",
                      "coreLens": "把交易问题拆成纪律、仓位和情绪偏差。",
                      "whyFit": "用户想要一套更稳的交易纠偏框架。",
                      "limitations": "不提供实时荐股。",
                      "prefill": {
                        "name": "交易纪律复盘顾问",
                        "focus": "交易纪律与执行纠偏",
                        "useCase": "帮助用户复盘交易动作和执行偏差",
                        "categories": ["投资", "交易"],
                        "bestFor": ["交易复盘"],
                        "notBestFor": ["实时荐股"],
                        "notes": "强调交易纪律。"
                      }
                    },
                    {
                      "key": "crypto-positioning",
                      "name": "加密资产仓位判断顾问",
                      "candidateType": "advisor_direction",
                      "coreLens": "围绕仓位暴露和节奏控制来判断动作。",
                      "whyFit": "适合高波动资产的仓位管理。",
                      "limitations": "不保证收益。",
                      "prefill": {
                        "name": "加密资产仓位判断顾问",
                        "focus": "加密资产仓位与节奏判断",
                        "useCase": "帮助用户判断加密资产仓位安排和减仓节奏",
                        "categories": ["投资", "加密资产"],
                        "bestFor": ["仓位判断"],
                        "notBestFor": ["实时荐股"],
                        "notes": "强调仓位暴露。 "
                      }
                    },
                    {
                      "key": "investment-decision",
                      "name": "投资判断校准顾问",
                      "candidateType": "advisor_direction",
                      "coreLens": "把投资问题拆成假设、赔率、风险暴露和认知偏差。",
                      "whyFit": "适合长期校准投资判断框架。",
                      "limitations": "不提供实时荐股。",
                      "prefill": {
                        "name": "投资判断校准顾问",
                        "focus": "投资判断与风险复盘",
                        "useCase": "帮助用户复盘投资选择、识别假设和风险",
                        "categories": ["投资", "决策"],
                        "bestFor": ["投资复盘"],
                        "notBestFor": ["实时荐股"],
                        "notes": "强调赔率、假设验证和风险暴露。"
                      }
                    }
                  ]
                }
                """,
                usage=LlmUsage(promptTokens=1, completionTokens=1, totalTokens=2),
                finishReason="stop",
            )

    def fake_create_llm_client(model_override=None):
        captured["model_override"] = model_override
        return FakeClient()

    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("ADVISOR_CREATE_INTAKE_MODEL", "intake-specialist-v1")
    monkeypatch.setattr("app.llm.service.create_llm_client", fake_create_llm_client)

    result = generate_create_intake_candidates(
        query="我想找一个更会做投资判断的人",
        use_case="帮我复盘最近几次投资决策",
        notes="希望风格理性直接",
        template_hints=[],
    )

    assert captured["model_override"] == "intake-specialist-v1"
    assert "帮我复盘最近几次投资决策" in captured["messages"][0]["content"]
    assert result is not None
    assert result["normalizedNeed"] == "用户需要一个投资判断顾问方向。"
    assert len(result["candidates"]) == 3
    assert result["candidates"][0].key == "trading-discipline"


def test_generate_create_intake_candidates_returns_none_when_client_generate_raises(
    monkeypatch,
):
    class FakeClient:
        def generate(self, messages):
            raise RuntimeError("provider exploded")

    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setattr(
        "app.llm.service.create_llm_client",
        lambda model_override=None: FakeClient(),
    )

    result = generate_create_intake_candidates(
        query="我想找一个更会做投资判断的人",
        use_case="帮我复盘最近几次投资决策",
        notes="希望风格理性直接",
        template_hints=[],
    )

    assert result is None


def test_generate_create_intake_candidates_returns_none_for_non_json_text(monkeypatch):
    class FakeClient:
        def generate(self, messages):
            return LlmResult(
                model="test-intake-model",
                answer="这看起来更像投资方向，我建议你考虑复盘框架。",
                usage=LlmUsage(promptTokens=1, completionTokens=1, totalTokens=2),
                finishReason="stop",
            )

    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setattr(
        "app.llm.service.create_llm_client",
        lambda model_override=None: FakeClient(),
    )

    result = generate_create_intake_candidates(
        query="我想找一个更会做投资判断的人",
        use_case="帮我复盘最近几次投资决策",
        notes="希望风格理性直接",
        template_hints=[],
    )

    assert result is None
