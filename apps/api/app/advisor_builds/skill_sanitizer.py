from __future__ import annotations

import re
from difflib import SequenceMatcher


OPENING_SECTION_HEADING = "## 可以这样开场"
_SECTION_HEADING_RE = re.compile(r"^##\s+")
_LEADING_BULLET_RE = re.compile(r"^\s*[-*]\s+")

_NOISY_FRAGMENTS = (
    "关键词：",
    "关键词:",
    "processon",
    "年度总结模板",
    "rss",
    "podcast episode list",
    "加载中",
    "相关内容",
)
_TEMPLATE_HINTS = (
    "模板",
    "清单",
    "合集",
    "资料",
    "关键词",
    "processon",
    "rss",
)
_QUESTION_ENDINGS = ("？", "?", "吗", "么", "呢")
_SIMILARITY_THRESHOLD = 0.82
_LONG_EXCERPT_MAX_LENGTH = 70
_LONG_EXCERPT_HINTS = (
    "详细谈到",
    "提到",
    "认为",
    "指出",
    "写道",
    "说过",
    "访谈里",
    "播客里",
    "文章里",
)
_MULTI_SPEAKER_PATTERNS = (
    re.compile(r"^[^，。,；;：:]{1,12}认为"),
    re.compile(r"^[^，。,；;：:]{1,12}助手"),
)


def sanitize_skill_markdown(markdown: str) -> str:
    lines = markdown.splitlines()
    start_index = _find_opening_section_start(lines)
    if start_index is None:
        return markdown

    end_index = _find_section_end(lines, start_index + 1)
    sanitized_lines = _sanitize_opening_lines(lines[start_index + 1 : end_index])
    rewritten = lines[: start_index + 1] + sanitized_lines + lines[end_index:]
    result = "\n".join(rewritten)
    if markdown.endswith("\n"):
        return f"{result}\n"
    return result


def _find_opening_section_start(lines: list[str]) -> int | None:
    for index, line in enumerate(lines):
        if line.strip() == OPENING_SECTION_HEADING:
            return index
    return None


def _find_section_end(lines: list[str], start_index: int) -> int:
    for index in range(start_index, len(lines)):
        if _SECTION_HEADING_RE.match(lines[index]):
            return index
    return len(lines)


def _sanitize_opening_lines(lines: list[str]) -> list[str]:
    kept: list[str] = []
    seen_signatures: list[str] = []
    for line in lines:
        text = _strip_bullet(line)
        if text is None:
            kept.append(line)
            continue
        if not text or _is_noisy_opener(text):
            continue
        signature = _similarity_signature(text)
        if signature and any(
            SequenceMatcher(None, signature, existing).ratio() >= _SIMILARITY_THRESHOLD
            for existing in seen_signatures
        ):
            continue
        kept.append(line.rstrip())
        if signature:
            seen_signatures.append(signature)
    return kept


def _strip_bullet(line: str) -> str | None:
    if not _LEADING_BULLET_RE.match(line):
        return None
    return _LEADING_BULLET_RE.sub("", line).strip()


def _is_noisy_opener(text: str) -> bool:
    lowered = text.lower()
    if any(fragment in lowered for fragment in _NOISY_FRAGMENTS):
        return True
    if _looks_like_template_title(text):
        return True
    if _looks_like_multi_speaker_noise(text):
        return True
    if _looks_like_long_excerpt(text):
        return True
    return False


def _looks_like_template_title(text: str) -> bool:
    lowered = text.lower()
    has_separator = any(separator in text for separator in ("｜", "|", "/", "·", "•"))
    has_template_hint = any(hint in lowered for hint in _TEMPLATE_HINTS)
    looks_like_question = any(text.endswith(ending) for ending in _QUESTION_ENDINGS)
    if has_separator and has_template_hint and not looks_like_question:
        return True
    if has_template_hint and not looks_like_question and len(text) <= 20:
        return True
    return False


def _looks_like_multi_speaker_noise(text: str) -> bool:
    if any(pattern.search(text) for pattern in _MULTI_SPEAKER_PATTERNS):
        return True
    if "某模板建议" in text:
        return True
    if _starts_with_named_subject_advice(text):
        return True
    return False


def _starts_with_named_subject_advice(text: str) -> bool:
    if "建议" not in text:
        return False
    suggestion_index = text.find("建议")
    if suggestion_index <= 0 or suggestion_index > 12:
        return False
    subject = text[:suggestion_index]
    if any(marker in subject for marker in ("我", "你", "我们", "有什么", "如何", "怎么")):
        return False
    if "？" in text or "?" in text:
        return False
    return True


def _looks_like_long_excerpt(text: str) -> bool:
    if len(text) <= _LONG_EXCERPT_MAX_LENGTH:
        return False
    if any(text.endswith(ending) for ending in _QUESTION_ENDINGS):
        return False
    return any(hint in text for hint in _LONG_EXCERPT_HINTS)


def _similarity_signature(text: str) -> str:
    normalized = text
    for prefix in (
        "如果",
        "请用",
        "请从",
        "请",
        "按",
    ):
        if normalized.startswith(prefix):
            normalized = normalized[len(prefix) :]
            break
    normalized = re.sub(r"^[^，。,；;：:]*[，,]\s*", "", normalized)
    normalized = normalized.replace("这个顾问的", "")
    normalized = normalized.replace("视角", "")
    normalized = normalized.replace("出发", "")
    normalized = normalized.replace("帮我", "")
    normalized = normalized.replace("告诉我", "")
    normalized = normalized.replace("来看", "")
    normalized = re.sub(r"[^\w\u4e00-\u9fff]", "", normalized)
    return normalized
