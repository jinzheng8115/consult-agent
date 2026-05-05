from __future__ import annotations

import html
import json
import re
from urllib import error, parse, request

from app.advisor_builds.research import extract_advisor_subject
from app.llm.client import get_setting


_SEARCH_ENDPOINT = "https://duckduckgo.com/html/"
_TAVILY_SEARCH_ENDPOINT = "https://api.tavily.com/search"
_SEARXNG_SEARCH_PATH = "/search"
_USER_AGENT = "ai-consult-agent/0.1"
_SUPPORTED_CONTENT_MARKERS = ("text", "html", "json", "xml")
_DEFAULT_HTTP_TIMEOUT_SECONDS = 10
_BELIEF_HINTS = (
    "长期主义",
    "不懂不做",
    "商业本质",
    "能力圈",
    "用户价值",
    "第一性原理",
    "系统思考",
    "长期投资",
)
_TONE_HINTS = {
    "直接": ("直接", "坦率", "直截了当"),
    "克制": ("克制", "冷静", "理性"),
    "长期导向": ("长期", "long-term"),
    "务实": ("务实", "实践", "practical"),
    "结构化": ("框架", "方法", "步骤", "systematic"),
}
_LIMIT_TOKENS = ("边界", "限制", "不适合", "不负责", "不能替代", "避免")
_LOW_SIGNAL_HOST_TOKENS = (
    "podcasts.apple.com",
    "podnews.net",
    "xiaoyuzhoufm.com",
    "listennotes.com",
    "open.spotify.com",
)
_LOW_SIGNAL_URL_TOKENS = (
    "/podcast/",
    "/episodes",
    "/episode/",
    "/rss",
)
_LOW_SIGNAL_TEXT_TOKENS = (
    "apple podcasts",
    "podcast episode list",
    "episodes",
    "rss feed",
    "相关内容",
    "图表来源",
    "听播客",
    "已订阅",
    "privacy:",
    "loading",
    "问卷链接",
    "仅供参考，不构成任何市场预测",
)
_TIMESTAMP_PATTERN = re.compile(r"(?:^|[\s(])\d{1,2}:\d{2}(?::\d{2})?(?:[\s)|]|$)")
_RECENCY_BADGE_PATTERN = re.compile(r"\b\d+\s*(?:[smhd]|sec|min|hrs?|days?)\s+ago\b", flags=re.I)
_EMOJI_PATTERN = re.compile(
    "["
    "\U0001F300-\U0001FAFF"
    "\U00002700-\U000027BF"
    "\U00002600-\U000026FF"
    "]",
)


def search_web(query: str, max_results: int = 5) -> list[dict[str, str]]:
    normalized_query = " ".join(str(query or "").split())
    if not normalized_query:
        return []

    capped_results = max(1, min(int(max_results or 5), 10))
    provider_results = [
        _search_web_with_tavily(normalized_query, max_results=capped_results),
        _search_web_with_duckduckgo(normalized_query, max_results=capped_results),
        _search_web_with_searxng(normalized_query, max_results=capped_results),
    ]
    return _merge_search_results(provider_results, limit=capped_results)


def _search_web_with_tavily(query: str, max_results: int) -> list[dict[str, str]]:
    api_key = (get_setting("TAVILY_API_KEY", "") or "").strip()
    if not api_key:
        return []

    payload = {
        "query": query,
        "topic": "general",
        "search_depth": "basic",
        "include_answer": False,
        "include_raw_content": "text",
        "max_results": max(1, min(int(max_results or 5), 10)),
    }
    http_request = request.Request(
        url=_TAVILY_SEARCH_ENDPOINT,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": _USER_AGENT,
        },
        method="POST",
    )

    try:
        with request.urlopen(http_request, timeout=_http_timeout_seconds()) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (error.HTTPError, error.URLError, TimeoutError, ValueError, json.JSONDecodeError):
        return []

    results = body.get("results", [])
    if not isinstance(results, list):
        return []

    normalized_results: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for item in results:
        if not isinstance(item, dict):
            continue
        url = str(item.get("url") or "").strip()
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)
        normalized_results.append(
            {
                "url": url,
                "title": str(item.get("title") or url).strip()[:160] or url,
                "summary": str(item.get("content") or "").strip()[:2000],
                "rawContent": str(item.get("raw_content") or "").strip()[:12000],
                "searchProvider": "tavily",
            }
        )
        if len(normalized_results) >= max_results:
            break

    return normalized_results


def _search_web_with_duckduckgo(query: str, max_results: int) -> list[dict[str, str]]:
    url = f"{_SEARCH_ENDPOINT}?{parse.urlencode({'q': query})}"
    http_request = request.Request(
        url,
        headers={"User-Agent": _USER_AGENT},
        method="GET",
    )

    try:
        with request.urlopen(http_request, timeout=_http_timeout_seconds()) as response:
            payload = response.read(50000).decode("utf-8", errors="replace")
    except Exception:
        return []

    results: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for match in re.finditer(
        r'<a[^>]+class="[^"]*result__a[^"]*"[^>]+href="(?P<href>[^"]+)"[^>]*>(?P<title>.*?)</a>',
        payload,
        flags=re.I | re.S,
    ):
        resolved_url = _resolve_search_result_url(match.group("href"))
        if not resolved_url or resolved_url in seen_urls:
            continue
        seen_urls.add(resolved_url)
        results.append(
            {
                "url": resolved_url,
                "title": _strip_tags(match.group("title"))[:160] or resolved_url,
                "searchProvider": "duckduckgo",
            }
        )
        if len(results) >= max_results:
            break

    return results


def _search_web_with_searxng(query: str, max_results: int) -> list[dict[str, str]]:
    url = _build_searxng_search_url(get_setting("SEARXNG_BASE_URL", ""), query)
    if not url:
        return []
    http_request = request.Request(
        url,
        headers={"User-Agent": _USER_AGENT},
        method="GET",
    )

    try:
        with request.urlopen(http_request, timeout=_http_timeout_seconds()) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (error.HTTPError, error.URLError, TimeoutError, ValueError, json.JSONDecodeError):
        return []

    results = body.get("results", [])
    if not isinstance(results, list):
        return []

    normalized_results: list[dict[str, str]] = []
    seen_urls: set[str] = set()
    for item in results:
        if not isinstance(item, dict):
            continue
        url_value = str(item.get("url") or "").strip()
        if not url_value or url_value in seen_urls:
            continue
        seen_urls.add(url_value)
        normalized_results.append(
            {
                "url": url_value,
                "title": str(item.get("title") or url_value).strip()[:160] or url_value,
                "summary": str(item.get("content") or "").strip()[:2000],
                "searchProvider": "searxng",
            }
        )
        if len(normalized_results) >= max_results:
            break

    return normalized_results


def _build_searxng_search_url(base_url: str, query: str) -> str:
    normalized_base = str(base_url or "").strip().rstrip("/")
    if not normalized_base:
        return ""

    if normalized_base.endswith(_SEARXNG_SEARCH_PATH):
        search_base = normalized_base
    else:
        search_base = f"{normalized_base}{_SEARXNG_SEARCH_PATH}"

    return (
        f"{search_base}?"
        f"{parse.urlencode({'q': query, 'format': 'json', 'language': 'all'})}"
    )


def fetch_page_text(url: str, max_chars: int = 12000) -> str:
    normalized_url = str(url or "").strip()
    if not normalized_url.startswith(("http://", "https://")):
        raise ValueError("Only http and https URLs are supported.")

    http_request = request.Request(
        normalized_url,
        headers={"User-Agent": _USER_AGENT},
        method="GET",
    )
    with request.urlopen(http_request, timeout=_http_timeout_seconds()) as response:
        content_type = (response.headers.get("content-type") or "").lower()
        if content_type and not any(marker in content_type for marker in _SUPPORTED_CONTENT_MARKERS):
            raise ValueError(f"Unsupported content type: {content_type}")
        payload = response.read(max(1, int(max_chars or 12000))).decode(
            "utf-8",
            errors="replace",
        )
    return _compact_text(payload)[: max(1, int(max_chars or 12000))]


def extract_source_signals(text: str) -> dict[str, object]:
    compact = _compact_text(text)
    if not compact:
        return {
            "beliefs": [],
            "patterns": [],
            "tone": [],
            "cases": [],
            "limits": [],
            "supportingSnippets": [],
            "sourceQualityNotes": ["来源正文为空或无法解析。"],
        }

    sentences = _split_sentences(compact)
    beliefs = _dedupe(
        [hint for hint in _BELIEF_HINTS if hint in compact]
        + _find_sentence_matches(
            sentences,
            ("认为", "强调", "主张", "原则", "核心", "本质"),
            limit=3,
        )
    )
    patterns = _find_sentence_matches(
        sentences,
        ("判断", "决策", "方法", "做法", "框架", "步骤", "实践"),
        limit=3,
    )
    tone = _dedupe(
        label
        for label, keywords in _TONE_HINTS.items()
        if any(keyword.lower() in compact.lower() for keyword in keywords)
    )
    cases = _find_sentence_matches(
        sentences,
        ("案例", "例如", "比如", "投资", "创业", "经营", "产品", "增长"),
        limit=3,
    )
    limits = _find_sentence_matches(sentences, _LIMIT_TOKENS, limit=3)

    snippets = _dedupe([*beliefs, *patterns, *cases, *limits], limit=4)
    quality_notes: list[str] = []
    if len(compact) < 180:
        quality_notes.append("来源正文较短，抽取覆盖度有限。")
    if not beliefs and not patterns:
        quality_notes.append("未识别出明显的信念或方法论表述。")

    return {
        "beliefs": beliefs,
        "patterns": patterns,
        "tone": tone,
        "cases": cases,
        "limits": limits,
        "supportingSnippets": snippets,
        "sourceQualityNotes": quality_notes,
    }


def execute_research_plan(
    request_payload: dict[str, object],
    plan: dict[str, object],
) -> dict[str, object]:
    if not isinstance(plan, dict) or not plan.get("publicWebEnabled"):
        return {"sources": [], "extractions": []}

    retrieval_budget = plan.get("retrievalBudget")
    budget = retrieval_budget if isinstance(retrieval_budget, dict) else {}
    max_sources = max(1, min(int(budget.get("maxSources") or 5), 10))
    max_fetch_chars = max(500, int(budget.get("maxFetchChars") or 12000))
    query = _build_search_query(request_payload, plan)
    raw_results = search_web(query, max_results=max_sources)
    results = raw_results if isinstance(raw_results, list) else []
    subject = extract_advisor_subject(request_payload.get("name"))
    advisor_type = str(plan.get("advisorType") or "").strip()

    sources: list[dict[str, object]] = []
    extractions: list[dict[str, object]] = []
    for item in results[:max_sources]:
        if not isinstance(item, dict):
            continue
        url = str(item.get("url") or "").strip()
        if not url:
            continue

        source_id = f"src_{len(sources) + 1}"
        title = str(item.get("title") or url).strip() or url
        if _should_skip_search_result(
            url=url,
            title=title,
            summary=str(item.get("summary") or ""),
            advisor_type=advisor_type,
            subject=subject,
        ):
            continue
        embedded_text = _extract_embedded_result_text(item, max_chars=max_fetch_chars)
        try:
            text = embedded_text or fetch_page_text(url, max_chars=max_fetch_chars)
        except Exception as exc:
            sources.append(
                {
                    "id": source_id,
                    "url": url,
                    "title": title,
                    "sourceType": "web",
                    "searchProvider": str(item.get("searchProvider") or "").strip() or None,
                    "credibility": _estimate_credibility(url),
                    "status": "failed",
                    "selected": False,
                    "summary": f"读取失败：{exc}",
                }
            )
            continue

        text = _sanitize_source_text(text)
        if not text:
            continue
        if advisor_type == "public_figure" and not _content_mentions_subject(
            text,
            subject=subject,
            title=title,
            summary=str(item.get("summary") or ""),
        ):
            continue

        sources.append(
            {
                "id": source_id,
                "url": url,
                "title": title,
                "sourceType": "web",
                "searchProvider": str(item.get("searchProvider") or "").strip() or None,
                "credibility": _estimate_credibility(url),
                "status": "ok",
                "selected": True,
                "summary": text[:240],
            }
        )
        extractions.append(
            {
                "sourceId": source_id,
                **extract_source_signals(text),
            }
        )

    return {"sources": sources, "extractions": extractions}


def run_slot_research(
    slot: dict[str, object],
    request_payload: dict[str, object],
    source_manifest: dict[str, object],
) -> dict[str, object]:
    slot_key = str(slot.get("key") or "").strip()
    if not slot_key:
        raise ValueError("Slot key is required.")

    plan = _build_slot_plan_for_execution(slot_key, source_manifest)
    result = execute_research_plan(request_payload, plan)
    sources = result.get("sources") if isinstance(result.get("sources"), list) else []
    extractions = (
        result.get("extractions") if isinstance(result.get("extractions"), list) else []
    )
    return {
        "slot": slot_key,
        "status": "ok",
        "sources": sources,
        "extractions": extractions,
        "highlights": _build_slot_highlights(extractions),
    }


def _build_search_query(
    request_payload: dict[str, object],
    plan: dict[str, object],
) -> str:
    advisor_type = str(plan.get("advisorType") or "").strip()
    subject = extract_advisor_subject(request_payload.get("name"))
    focus = str(request_payload.get("focus") or "").strip()
    use_case = str(request_payload.get("use_case") or "").strip()

    segments = _dedupe_query_segments(
        [
            subject.canonical_name,
            *subject.descriptors[:2],
            focus,
            use_case,
        ]
    )
    if advisor_type == "public_figure":
        segments.append("访谈 观点 方法论")
    elif advisor_type == "topic_advisor":
        segments.append("framework guide best practices")
    return " ".join(segments[:4]).strip()


def _build_slot_plan_for_execution(
    slot_key: str,
    source_manifest: dict[str, object],
) -> dict[str, object]:
    advisor_type = str(source_manifest.get("advisorType") or "").strip()
    if advisor_type not in {"public_figure", "known_topic_or_brand", "custom_or_fictional"}:
        advisor_type = "public_figure"

    slot_aliases = {
        "writings": "signature_beliefs",
        "conversations": "tone",
        "expression_dna": "tone",
        "external_views": "identity",
        "decisions": "signature_beliefs",
        "timeline": "identity",
    }

    return {
        "advisorType": advisor_type,
        "slots": ["identity", slot_aliases.get(slot_key, "signature_beliefs"), "tone"],
        "publicWebEnabled": True,
        "retrievalBudget": {"maxSources": 3, "maxFetchChars": 12000},
    }


def _build_slot_highlights(extractions: list[dict[str, object]]) -> list[str]:
    highlights: list[str] = []
    for extraction in extractions:
        if not isinstance(extraction, dict):
            continue
        highlights.extend(
            _coerce_string_items(extraction.get("beliefs"))
            + _coerce_string_items(extraction.get("patterns"))
            + _coerce_string_items(extraction.get("supportingSnippets"))
        )
        if len(highlights) >= 4:
            break
    return _dedupe(highlights, limit=4)


def _coerce_string_items(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    return [str(item).strip() for item in value if str(item).strip()]




def _estimate_credibility(url: str) -> str:
    host = (parse.urlparse(url).netloc or "").lower()
    if host.endswith((".org", ".edu", ".gov")) or host.startswith("docs."):
        return "high"
    if host:
        return "medium"
    return "low"


def _resolve_search_result_url(raw_url: str) -> str | None:
    candidate = html.unescape(str(raw_url or "").strip())
    if not candidate:
        return None
    parsed = parse.urlparse(candidate)
    if parsed.scheme in {"http", "https"}:
        return candidate
    if candidate.startswith("/"):
        query = parse.parse_qs(parsed.query)
        uddg = query.get("uddg", [])
        if uddg:
            resolved = parse.unquote(uddg[0]).strip()
            if resolved.startswith(("http://", "https://")):
                return resolved
    return None


def _extract_embedded_result_text(item: dict[str, object], *, max_chars: int) -> str:
    raw_content = str(item.get("rawContent") or "").strip()
    if raw_content:
        return _sanitize_source_text(raw_content)[: max(1, int(max_chars or 12000))]

    summary = str(item.get("summary") or "").strip()
    if summary:
        return _sanitize_source_text(summary)[: max(1, int(max_chars or 12000))]

    return ""


def _merge_search_results(
    provider_results: list[list[dict[str, str]]],
    *,
    limit: int,
) -> list[dict[str, str]]:
    merged: list[dict[str, str]] = []
    seen_urls: set[str] = set()

    for result_group in provider_results:
        if not isinstance(result_group, list):
            continue
        for item in result_group:
            if not isinstance(item, dict):
                continue
            url = str(item.get("url") or "").strip()
            if not url or url in seen_urls:
                continue
            seen_urls.add(url)
            merged.append(item)
            if len(merged) >= limit:
                return merged

    return merged


def _http_timeout_seconds() -> int:
    raw = get_setting("RESEARCH_HTTP_TIMEOUT_SECONDS", str(_DEFAULT_HTTP_TIMEOUT_SECONDS))
    try:
        return max(3, int(raw or _DEFAULT_HTTP_TIMEOUT_SECONDS))
    except (TypeError, ValueError):
        return _DEFAULT_HTTP_TIMEOUT_SECONDS


def _dedupe_query_segments(segments: list[str]) -> list[str]:
    normalized_segments: list[str] = []
    seen: set[str] = set()
    for segment in segments:
        candidate = " ".join(str(segment or "").split()).strip()
        if not candidate:
            continue
        key = candidate.lower()
        if key in seen:
            continue
        seen.add(key)
        normalized_segments.append(candidate)
    return normalized_segments


def _compact_text(text: str) -> str:
    without_scripts = re.sub(
        r"<script[\s\S]*?</script>|<style[\s\S]*?</style>",
        " ",
        str(text or ""),
        flags=re.I,
    )
    without_tags = re.sub(r"<[^>]+>", " ", without_scripts)
    return re.sub(r"\s+", " ", html.unescape(without_tags)).strip()


def _strip_tags(text: str) -> str:
    return _compact_text(text)


def _split_sentences(text: str) -> list[str]:
    sentences = re.split(r"[。！？!?；;\n]+", text)
    return [
        cleaned
        for sentence in sentences
        if (cleaned := _clean_sentence(sentence))
    ]


def _find_sentence_matches(
    sentences: list[str],
    keywords: tuple[str, ...],
    *,
    limit: int,
) -> list[str]:
    matches: list[str] = []
    for sentence in sentences:
        if _is_noise_sentence(sentence):
            continue
        if any(keyword.lower() in sentence.lower() for keyword in keywords):
            matches.append(sentence[:120])
        if len(matches) >= limit:
            break
    return _dedupe(matches, limit=limit)


def _dedupe(items: object, *, limit: int | None = None) -> list[str]:
    deduped: list[str] = []
    seen: set[str] = set()
    for item in items if isinstance(items, list | tuple | set) else list(items):
        candidate = str(item).strip()
        if not candidate or candidate in seen:
            continue
        deduped.append(candidate)
        seen.add(candidate)
        if limit is not None and len(deduped) >= limit:
            break
    return deduped


def _should_skip_search_result(
    *,
    url: str,
    title: str,
    summary: str,
    advisor_type: str,
    subject,
) -> bool:
    normalized_url = str(url or "").strip().lower()
    normalized_title = str(title or "").strip().lower()
    normalized_summary = str(summary or "").strip().lower()

    if any(token in normalized_url for token in _LOW_SIGNAL_HOST_TOKENS + _LOW_SIGNAL_URL_TOKENS):
        return True
    if any(token in normalized_title for token in _LOW_SIGNAL_TEXT_TOKENS):
        return True
    if advisor_type == "public_figure" and not _content_mentions_subject(
        " ".join((title, summary)),
        subject=subject,
        title=title,
        summary=summary,
    ):
        return True
    return False


def _sanitize_source_text(text: str) -> str:
    compact = _compact_text(text)
    if not compact:
        return ""

    sentences = re.split(r"[。！？!?；;\n]+", compact)
    cleaned_sentences = [
        cleaned
        for sentence in sentences
        if (cleaned := _clean_sentence(sentence))
    ]
    if cleaned_sentences:
        return "。".join(cleaned_sentences)
    return ""


def _clean_sentence(sentence: str) -> str:
    cleaned = str(sentence or "").strip(" ，,.;:[]()（）|/\\")
    cleaned = _RECENCY_BADGE_PATTERN.sub(" ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return ""
    if _is_noise_sentence(cleaned):
        return ""
    return cleaned


def _is_noise_sentence(sentence: str) -> bool:
    normalized = str(sentence or "").strip()
    if not normalized:
        return True
    lowered = normalized.lower()
    if _TIMESTAMP_PATTERN.search(normalized):
        return True
    if any(token in lowered for token in _LOW_SIGNAL_TEXT_TOKENS):
        return True
    if len(_EMOJI_PATTERN.findall(normalized)) >= 1:
        return True
    digit_ratio = sum(char.isdigit() for char in normalized) / max(len(normalized), 1)
    if digit_ratio >= 0.2:
        return True
    if normalized.count("...") >= 1 or "........................" in normalized:
        return True
    return False


def _content_mentions_subject(
    text: str,
    *,
    subject,
    title: str,
    summary: str,
) -> bool:
    candidate = " ".join(
        segment
        for segment in (text, title, summary)
        if segment
    ).lower()
    canonical = subject.canonical_name.strip().lower()
    if not canonical:
        return False
    if canonical.replace(" ", "") and canonical.replace(" ", "") in candidate.replace(" ", ""):
        return True

    if " " in canonical:
        parts = [part for part in canonical.split(" ") if len(part) >= 3]
        if len(parts) >= 2 and sum(part in candidate for part in parts) >= 2:
            return True

    for descriptor in subject.descriptors:
        descriptor_text = str(descriptor or "").strip().lower()
        if descriptor_text and descriptor_text in candidate:
            return True
    return False
