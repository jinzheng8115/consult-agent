from app.llm.client import (
    AnthropicLlmClient,
    OpenAiLlmClient,
    StubLlmClient,
    create_llm_client,
)


def test_create_llm_client_defaults_to_stub(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    client = create_llm_client()
    assert isinstance(client, StubLlmClient)
    assert client.model == "stub-advisor-v1"


def test_create_llm_client_supports_openai(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-openai-key")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-4.1-mini")
    client = create_llm_client()
    assert isinstance(client, OpenAiLlmClient)
    assert client.model == "gpt-4.1-mini"


def test_create_llm_client_supports_anthropic(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-anthropic-key")
    monkeypatch.setenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest")
    client = create_llm_client()
    assert isinstance(client, AnthropicLlmClient)
    assert client.model == "claude-3-5-sonnet-latest"
