import os
from abc import ABC, abstractmethod
from dataclasses import dataclass
import json
from pathlib import Path
from urllib import error, request

from .schemas import ChatMessage, LlmResult, LlmUsage

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_TIMEOUT_SECONDS = 30


def load_dotenv() -> None:
    dotenv_path = REPO_ROOT / ".env"
    if not dotenv_path.exists():
        return

    for raw_line in dotenv_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def get_setting(key: str, default: str | None = None) -> str | None:
    load_dotenv()
    return os.getenv(key, default)


class BaseLlmClient(ABC):
    model: str

    @abstractmethod
    def generate(self, messages: list[ChatMessage]) -> LlmResult:
        raise NotImplementedError


def _extract_text_parts(value: object) -> list[str]:
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else []

    if not isinstance(value, list):
        return []

    parts: list[str] = []
    for item in value:
        if isinstance(item, str):
            text = item.strip()
            if text:
                parts.append(text)
            continue

        if not isinstance(item, dict):
            continue

        text_value = item.get("text")
        if isinstance(text_value, str) and text_value.strip():
            parts.append(text_value.strip())

    return parts


def _extract_chat_completion_answer(message: object) -> str:
    if not isinstance(message, dict):
        return ""

    content_parts = _extract_text_parts(message.get("content"))
    if content_parts:
        return "\n".join(content_parts)

    reasoning_parts = _extract_text_parts(message.get("reasoning_content"))
    if reasoning_parts:
        return "\n".join(reasoning_parts)

    tool_calls = message.get("tool_calls")
    if isinstance(tool_calls, list) and tool_calls:
        return "模型返回了工具调用结果，但当前客户端还没有可展示的文本内容。"

    return ""


def _build_usage(
    prompt_tokens: int | None,
    completion_tokens: int | None,
    total_tokens: int | None = None,
) -> LlmUsage:
    prompt_value = prompt_tokens or 0
    completion_value = completion_tokens or 0
    total_value = total_tokens if total_tokens is not None else prompt_value + completion_value
    return LlmUsage(
        promptTokens=prompt_value,
        completionTokens=completion_value,
        totalTokens=total_value,
    )


def _post_json(
    url: str,
    payload: dict[str, object],
    headers: dict[str, str],
) -> dict[str, object]:
    timeout_seconds = int(get_setting("LLM_TIMEOUT_SECONDS", str(DEFAULT_TIMEOUT_SECONDS)) or DEFAULT_TIMEOUT_SECONDS)
    body = json.dumps(payload).encode("utf-8")
    http_request = request.Request(
        url=url,
        data=body,
        headers={
            "Content-Type": "application/json",
            **headers,
        },
        method="POST",
    )
    try:
        with request.urlopen(http_request, timeout=timeout_seconds) as response:
            return json.loads(response.read().decode("utf-8"))
    except error.HTTPError as exc:
        response_body = exc.read().decode("utf-8", errors="replace")
        raise ValueError(f"LLM provider request failed with status {exc.code}: {response_body}") from exc


@dataclass(slots=True)
class StubLlmClient(BaseLlmClient):
    model: str = "stub-advisor-v1"

    def generate(self, messages: list[ChatMessage]) -> LlmResult:
        user_question = next(
            (message["content"] for message in reversed(messages) if message["role"] == "user"),
            "",
        )
        system_context = next(
            (message["content"] for message in messages if message["role"] == "system"),
            "",
        )
        persona_line = system_context.splitlines()[0] if system_context else "Advisor"

        answer = (
            f"{persona_line}\n"
            f"Question: {user_question}\n"
            "This is a stub advisor response until a live provider is configured."
        )
        usage = LlmUsage(promptTokens=0, completionTokens=0, totalTokens=0)
        return LlmResult(
            model=self.model,
            answer=answer,
            usage=usage,
            finishReason="stop",
        )


@dataclass(slots=True)
class OpenAiLlmClient(BaseLlmClient):
    api_key: str
    base_url: str
    model: str
    api_format: str = "responses"

    def generate(self, messages: list[ChatMessage]) -> LlmResult:
        if self.api_format == "chat_completions":
            response = _post_json(
                url=f"{self.base_url.rstrip('/')}/chat/completions",
                payload={
                    "model": self.model,
                    "messages": messages,
                },
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                },
            )
            choices = response.get("choices", [])
            first_choice = choices[0] if isinstance(choices, list) and choices else {}
            message = first_choice.get("message", {}) if isinstance(first_choice, dict) else {}
            answer = _extract_chat_completion_answer(message)
            usage_payload = response.get("usage", {})
            usage = _build_usage(
                prompt_tokens=usage_payload.get("prompt_tokens") if isinstance(usage_payload, dict) else 0,
                completion_tokens=usage_payload.get("completion_tokens") if isinstance(usage_payload, dict) else 0,
                total_tokens=usage_payload.get("total_tokens") if isinstance(usage_payload, dict) else None,
            )
            return LlmResult(
                model=str(response.get("model", self.model)),
                answer=answer or "模型暂时没有返回可展示的文本内容。",
                usage=usage,
                finishReason=str(first_choice.get("finish_reason", "stop")) if isinstance(first_choice, dict) else "stop",
            )

        response = _post_json(
            url=f"{self.base_url.rstrip('/')}/responses",
            payload={
                "model": self.model,
                "input": messages,
            },
            headers={
                "Authorization": f"Bearer {self.api_key}",
            },
        )

        answer = str(response.get("output_text", "")).strip()
        if not answer:
            output = response.get("output", [])
            for item in output if isinstance(output, list) else []:
                contents = item.get("content", [])
                for content_item in contents if isinstance(contents, list) else []:
                    if content_item.get("type") == "output_text":
                        answer = str(content_item.get("text", "")).strip()
                        break
                if answer:
                    break

        usage_payload = response.get("usage", {})
        usage = _build_usage(
            prompt_tokens=usage_payload.get("input_tokens") if isinstance(usage_payload, dict) else 0,
            completion_tokens=usage_payload.get("output_tokens") if isinstance(usage_payload, dict) else 0,
            total_tokens=usage_payload.get("total_tokens") if isinstance(usage_payload, dict) else None,
        )
        return LlmResult(
            model=str(response.get("model", self.model)),
            answer=answer or "模型暂时没有返回可展示的文本内容。",
            usage=usage,
            finishReason=str(response.get("status", "completed")),
        )


@dataclass(slots=True)
class AnthropicLlmClient(BaseLlmClient):
    api_key: str
    base_url: str
    model: str
    version: str

    def generate(self, messages: list[ChatMessage]) -> LlmResult:
        system_message = next(
            (message["content"] for message in messages if message["role"] == "system"),
            "",
        )
        non_system_messages = [
            {
                "role": message["role"],
                "content": message["content"],
            }
            for message in messages
            if message["role"] != "system"
        ]
        response = _post_json(
            url=f"{self.base_url.rstrip('/')}/messages",
            payload={
                "model": self.model,
                "max_tokens": 1024,
                "system": system_message,
                "messages": non_system_messages,
            },
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": self.version,
            },
        )

        content_blocks = response.get("content", [])
        answer_parts: list[str] = []
        for block in content_blocks if isinstance(content_blocks, list) else []:
            if block.get("type") == "text":
                answer_parts.append(str(block.get("text", "")).strip())

        usage_payload = response.get("usage", {})
        usage = _build_usage(
            prompt_tokens=usage_payload.get("input_tokens") if isinstance(usage_payload, dict) else 0,
            completion_tokens=usage_payload.get("output_tokens") if isinstance(usage_payload, dict) else 0,
        )
        return LlmResult(
            model=str(response.get("model", self.model)),
            answer="\n".join(part for part in answer_parts if part) or "模型暂时没有返回可展示的文本内容。",
            usage=usage,
            finishReason=str(response.get("stop_reason", "end_turn")),
        )


def create_llm_client(model_override: str | None = None) -> BaseLlmClient:
    provider = (get_setting("LLM_PROVIDER", "stub") or "stub").lower()

    if provider == "openai":
        api_key = get_setting("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        return OpenAiLlmClient(
            api_key=api_key,
            base_url=get_setting("OPENAI_BASE_URL", "https://api.openai.com/v1")
            or "https://api.openai.com/v1",
            model=model_override or get_setting("OPENAI_MODEL", "gpt-4.1-mini") or "gpt-4.1-mini",
            api_format=get_setting("OPENAI_API_FORMAT", "responses") or "responses",
        )

    if provider == "anthropic":
        api_key = get_setting("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY is required when LLM_PROVIDER=anthropic")
        return AnthropicLlmClient(
            api_key=api_key,
            base_url=get_setting("ANTHROPIC_BASE_URL", "https://api.anthropic.com/v1")
            or "https://api.anthropic.com/v1",
            model=model_override or get_setting("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest")
            or "claude-3-5-sonnet-latest",
            version=get_setting("ANTHROPIC_VERSION", "2023-06-01") or "2023-06-01",
        )

    if provider != "stub":
        raise ValueError(
            "Unsupported LLM_PROVIDER. Expected one of: stub, openai, anthropic."
        )

    return StubLlmClient(model=model_override or get_setting("LLM_MODEL", "stub-advisor-v1") or "stub-advisor-v1")
