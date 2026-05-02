from app.llm.client import (
    AnthropicLlmClient,
    OpenAiLlmClient,
    StubLlmClient,
    create_llm_client,
)


def test_create_llm_client_defaults_to_stub(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "stub")
    monkeypatch.setenv("LLM_MODEL", "stub-advisor-v1")
    client = create_llm_client()
    assert isinstance(client, StubLlmClient)
    assert client.model == "stub-advisor-v1"


def test_create_llm_client_supports_openai(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-4.1-mini")
    monkeypatch.setenv("OPENAI_API_FORMAT", "responses")
    client = create_llm_client()
    assert isinstance(client, OpenAiLlmClient)
    assert client.model == "gpt-4.1-mini"
    assert client.api_format == "responses"


def test_create_llm_client_supports_deepseek_via_openai_compat(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-deepseek-key")
    monkeypatch.setenv("OPENAI_MODEL", "deepseek-chat")
    monkeypatch.setenv("OPENAI_BASE_URL", "https://api.deepseek.com/v1")
    monkeypatch.setenv("OPENAI_API_FORMAT", "chat_completions")
    client = create_llm_client()
    assert isinstance(client, OpenAiLlmClient)
    assert client.model == "deepseek-chat"
    assert client.base_url == "https://api.deepseek.com/v1"
    assert client.api_format == "chat_completions"


def test_create_llm_client_supports_anthropic(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-anthropic-key")
    monkeypatch.setenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest")
    client = create_llm_client()
    assert isinstance(client, AnthropicLlmClient)
    assert client.model == "claude-3-5-sonnet-latest"


def test_openai_chat_completions_reads_string_content(monkeypatch):
    client = OpenAiLlmClient(
        api_key="test-key",
        base_url="https://api.example.com/v1",
        model="test-model",
        api_format="chat_completions",
    )
    monkeypatch.setattr(
        "app.llm.client._post_json",
        lambda **_: {
            "model": "test-model",
            "choices": [
                {
                    "message": {
                        "content": "这是正常返回的正文。",
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 11,
                "completion_tokens": 7,
                "total_tokens": 18,
            },
        },
    )

    result = client.generate([{"role": "user", "content": "你好"}])

    assert result.answer == "这是正常返回的正文。"
    assert result.finishReason == "stop"
    assert result.usage.totalTokens == 18


def test_openai_chat_completions_falls_back_to_reasoning_content(monkeypatch):
    client = OpenAiLlmClient(
        api_key="test-key",
        base_url="https://api.example.com/v1",
        model="deepseek-v4-flash",
        api_format="chat_completions",
    )
    monkeypatch.setattr(
        "app.llm.client._post_json",
        lambda **_: {
            "model": "deepseek-v4-flash",
            "choices": [
                {
                    "message": {
                        "content": "",
                        "reasoning_content": "先看问题本质，再拆下一步。",
                    },
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 13,
                "completion_tokens": 9,
                "total_tokens": 22,
            },
        },
    )

    result = client.generate([{"role": "user", "content": "我该怎么选"}])

    assert result.answer == "先看问题本质，再拆下一步。"
    assert result.usage.totalTokens == 22


def test_openai_chat_completions_handles_tool_only_message(monkeypatch):
    client = OpenAiLlmClient(
        api_key="test-key",
        base_url="https://api.example.com/v1",
        model="test-model",
        api_format="chat_completions",
    )
    monkeypatch.setattr(
        "app.llm.client._post_json",
        lambda **_: {
            "model": "test-model",
            "choices": [
                {
                    "message": {
                        "content": "",
                        "tool_calls": [{"id": "call_1", "type": "function"}],
                    },
                    "finish_reason": "tool_calls",
                }
            ],
            "usage": {},
        },
    )

    result = client.generate([{"role": "user", "content": "帮我查一下"}])

    assert result.answer == "模型返回了工具调用结果，但当前客户端还没有可展示的文本内容。"
    assert result.finishReason == "tool_calls"
