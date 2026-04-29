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
