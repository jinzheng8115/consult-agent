from __future__ import annotations

import re

from .schemas import AdvisorBuildValidation


_NOT_FIT_SUGGESTION_MARKERS = (
    "建议",
    "请先",
    "先去",
    "先找",
    "优先",
    "最好",
    "不如",
    "改问",
)

_SCRAPE_RESIDUE_PATTERNS = (
    r"上一篇[：:]",
    r"下一篇[：:]",
    r"点击展开全文",
    r"相关阅读",
    r"责任编辑[：:]",
    r"返回搜狐",
    r"打开网易新闻",
    r"APP内阅读",
    r"扫码(?:阅读|查看)",
    r"ProcessOn",
    r"关键词：",
    r"年度总结模板",
    r"\bRSS\b",
    r"Podcast episode list",
)

_MIXED_SUBJECT_PATTERNS = (
    r"某 AI 助手认为",
    r"另一位顾问",
    r"另一个顾问",
    r"某模板建议",
    r"我们作为平台(?:方)?",
    r"平台方建议",
)

_SECTION_RE = re.compile(r"^##\s+(.+?)\s*$", flags=re.MULTILINE)
_TITLE_OR_EXCERPT_PATTERNS = (
    r"关键词：",
    r"年度总结模板",
    r"\bRSS\b",
    r"Podcast episode list",
    r"ProcessOn",
    r"(?:播客|Podcast).*(?:第\d+期|episode)",
    r".*(?:访谈实录|文章合集|阅读清单|来源汇总)$",
)


def extract_frontmatter(markdown: str) -> tuple[dict[str, str], list[str]]:
    errors: list[str] = []
    if not markdown.startswith("---\n"):
        return {}, ["缺少 YAML frontmatter。"]

    closing_index = markdown.find("\n---", 4)
    if closing_index < 0:
        return {}, ["YAML frontmatter 缺少结束分隔符。"]

    raw_frontmatter = markdown[4:closing_index].strip("\n")
    fields: dict[str, str] = {}
    current_key: str | None = None
    for line in raw_frontmatter.splitlines():
        if not line.strip():
            continue
        if line.startswith((" ", "\t")) and current_key:
            fields[current_key] = f"{fields[current_key]}\n{line.strip()}".strip()
            continue
        if ":" not in line:
            errors.append(f"YAML frontmatter 存在无法解析的行：{line}")
            continue
        key, value = line.split(":", 1)
        current_key = key.strip()
        fields[current_key] = value.strip().strip('"').strip("'")

    return fields, errors


def validate_skill(
    markdown: str,
    profile: dict[str, object],
    *,
    slug: str,
) -> AdvisorBuildValidation:
    errors: list[str] = []
    warnings: list[str] = []
    required_sections = (
        "角色扮演规则（最重要）",
        "回答工作流（Agentic Protocol）",
        "身份卡",
        "核心心智模型",
        "决策启发式",
        "表达DNA",
        "人物时间线（关键节点）",
        "价值观与反模式",
        "智识谱系",
        "诚实边界",
        "附录：调研来源",
    )
    frontmatter, frontmatter_errors = extract_frontmatter(markdown)
    errors.extend(frontmatter_errors)
    expected_name = f"{slug}-perspective"
    if frontmatter.get("name") != expected_name:
        errors.append(f"frontmatter name 必须是 {expected_name}。")
    if not frontmatter.get("description"):
        errors.append("缺少 description。")
    if "# " not in markdown:
        errors.append("缺少一级标题。")
    if "诚实边界" not in markdown:
        errors.append("缺少诚实边界。")
    if "不代表本人" not in markdown:
        errors.append("缺少不代表本人的边界说明。")
    for section in required_sections:
        if section not in markdown:
            errors.append(f"缺少章节：{section}。")
    if not str(profile.get("routerSummary", "")).strip():
        errors.append("profile.json 缺少 routerSummary。")
    if not isinstance(profile.get("expertise"), list) or not profile.get("expertise"):
        errors.append("profile.json 缺少 expertise。")
    if not isinstance(profile.get("exampleQuestions"), list) or not profile.get(
        "exampleQuestions"
    ):
        errors.append("profile.json 缺少 exampleQuestions。")

    not_fit_section = _extract_section_content(markdown, "不适合处理")
    if _has_suggestion_sentence(not_fit_section):
        warnings.append("markdown 的“不适合处理”章节里混入了建议句，请只保留能力边界。")
    if _has_not_best_for_suggestion(profile):
        warnings.append("profile.json 的“不适合处理”里混入了建议句，请只保留能力边界。")

    if _has_scrape_residue(markdown, profile):
        errors.append("检测到明显抓取残留，请清理导航词、文章来源残片或站点操作提示。")
    if _has_mixed_subjects(markdown, profile):
        errors.append("检测到多主体混杂，请统一为单一顾问身份。")
    if _has_title_like_openers(markdown):
        errors.append("检测到“可以这样开场”更像资料标题或来源摘录，请重写成真实用户会问的问题。")

    return AdvisorBuildValidation(ok=not errors, errors=errors, warnings=warnings)


def _has_not_best_for_suggestion(profile: dict[str, object]) -> bool:
    items = profile.get("notBestFor")
    if not isinstance(items, list):
        return False

    for item in items:
        text = str(item).strip()
        if not text:
            continue
        if _has_suggestion_sentence(text):
            return True
    return False


def _has_scrape_residue(markdown: str, profile: dict[str, object]) -> bool:
    candidates = [markdown]
    for key in (
        "routerSummary",
        "notes",
        "bestFor",
        "notBestFor",
        "conversationStarters",
        "qualityWarnings",
    ):
        value = profile.get(key)
        if isinstance(value, list):
            candidates.extend(str(item) for item in value)
        elif value is not None:
            candidates.append(str(value))

    combined = "\n".join(item for item in candidates if item).strip()
    if not combined:
        return False

    return any(re.search(pattern, combined, flags=re.IGNORECASE) for pattern in _SCRAPE_RESIDUE_PATTERNS)


def _has_mixed_subjects(markdown: str, profile: dict[str, object]) -> bool:
    combined = "\n".join(
        item
        for item in (
            markdown,
            str(profile.get("routerSummary") or ""),
            "\n".join(str(item) for item in profile.get("conversationStarters", []) or []),
        )
        if item
    )
    return any(re.search(pattern, combined) for pattern in _MIXED_SUBJECT_PATTERNS)


def _has_title_like_openers(markdown: str) -> bool:
    for title, body in _extract_sections(markdown):
        if "开场" not in title:
            continue
        entries = _section_entries(body)
        if not entries:
            continue
        suspicious_count = sum(1 for entry in entries if _looks_like_title_or_excerpt(entry))
        threshold = max(2, (len(entries) + 1) // 2)
        if suspicious_count >= threshold:
            return True
    return False


def _has_suggestion_sentence(text: str) -> bool:
    normalized = str(text).strip()
    if not normalized:
        return False
    return any(marker in normalized for marker in _NOT_FIT_SUGGESTION_MARKERS)


def _extract_section_content(markdown: str, section_title: str) -> str:
    for title, body in _extract_sections(markdown):
        if title == section_title:
            return body
    return ""


def _extract_sections(markdown: str) -> list[tuple[str, str]]:
    matches = list(_SECTION_RE.finditer(markdown))
    sections: list[tuple[str, str]] = []
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(markdown)
        sections.append((match.group(1).strip(), markdown[start:end].strip()))
    return sections


def _section_entries(body: str) -> list[str]:
    entries: list[str] = []
    for raw_line in body.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        line = re.sub(r"^[-*]\s*", "", line)
        if line:
            entries.append(line)
    return entries


def _looks_like_title_or_excerpt(text: str) -> bool:
    normalized = str(text).strip()
    if not normalized:
        return False
    if any(re.search(pattern, normalized, flags=re.IGNORECASE) for pattern in _SCRAPE_RESIDUE_PATTERNS):
        return True
    if "？" in normalized or "?" in normalized:
        return False
    return any(
        re.search(pattern, normalized, flags=re.IGNORECASE)
        for pattern in _TITLE_OR_EXCERPT_PATTERNS
    )
