from __future__ import annotations

import hashlib
import json
import re
import uuid
import unicodedata
from pathlib import Path

from app.agent_runtime.artifacts import ArtifactStore, utc_now
from app.agent_runtime.engine import RuntimeEngine
from app.agent_runtime.schemas import RuntimeJob
from app.llm.client import get_setting
from app.personas.service import get_persona

try:
    from pypinyin import lazy_pinyin
except ImportError:  # pragma: no cover - covered by fallback behavior tests
    lazy_pinyin = None

from .publisher import publish_advisor_artifacts
from .schemas import (
    AdvisorBuildCreateRequest,
    AdvisorBuildCreateResponse,
    AdvisorBuildEvent,
    AdvisorBuildPublishResponse,
    AdvisorBuildDarwinReport,
    AdvisorBuildResearchPreview,
    AdvisorBuildSource,
    AdvisorBuildStatus,
    AdvisorBuildValidation,
)
from .validator import extract_frontmatter, validate_skill
from .workflow import (
    MAX_SOURCE_CHARS,
    create_advisor_build_steps,
    repair_skill_markdown,
)

REPO_ROOT = Path(__file__).resolve().parents[4]
RUNTIME_DIR = REPO_ROOT / "runtime" / "advisor-builds"
CUSTOM_EXAMPLES_DIR = REPO_ROOT / "examples" / "custom"
TEMPLATE_PATH = REPO_ROOT / "references" / "skill-template.md"
EXTRACTION_FRAMEWORK_PATH = REPO_ROOT / "references" / "extraction-framework.md"

_STORE = ArtifactStore(RUNTIME_DIR)


def advisor_creation_enabled() -> bool:
    value = (get_setting("ADVISOR_CREATION_ENABLED", "false") or "false").lower()
    return value in {"1", "true", "yes", "on"}


def create_advisor_build(payload: AdvisorBuildCreateRequest) -> AdvisorBuildCreateResponse:
    return _create_advisor_build(payload)


def _create_advisor_build(
    payload: AdvisorBuildCreateRequest,
    *,
    slug_override: str | None = None,
    rebuild_of_slug: str | None = None,
) -> AdvisorBuildCreateResponse:
    build_id = f"ab_{uuid.uuid4().hex[:12]}"
    slug = slug_override or _make_available_slug(payload.name)
    _STORE.create_build_dirs(build_id)

    now = utc_now()
    _STORE.write_job(
        RuntimeJob(
            id=build_id,
            status="queued",
            name=payload.name,
            slug=slug,
            current_step="queued",
            error=None,
            request={
                "name": payload.name,
                "focus": payload.focus,
                "use_case": payload.use_case,
                "notes": payload.notes,
                "reference_urls": [str(url) for url in payload.reference_urls],
                "source_ids": payload.source_ids,
                "source_texts": payload.source_texts,
                "best_for": payload.best_for,
                "not_best_for": payload.not_best_for,
                "categories": payload.categories,
                "rebuild_of_slug": rebuild_of_slug,
            },
            created_at=now,
            updated_at=now,
        )
    )
    _STORE.append_event(build_id, "queued", "顾问创建任务已建立。")
    return AdvisorBuildCreateResponse(id=build_id, status="queued", slug=slug)


def create_rebuild_advisor_build(persona_slug: str) -> AdvisorBuildCreateResponse:
    persona = get_persona(persona_slug)
    if persona is None:
        raise FileNotFoundError(f"Persona not found: {persona_slug}")

    profile = persona.profile if isinstance(persona.profile, dict) else {}
    summary = str(
        profile.get("summary") or profile.get("routerSummary") or persona.summary
    ).strip()
    normalized_summary = _normalize_rebuild_summary(summary)
    notes = _compose_rebuild_notes(profile, summary)
    payload = AdvisorBuildCreateRequest(
        name=str(profile.get("name") or persona.name).strip() or persona.name,
        focus=normalized_summary or None,
        use_case=normalized_summary or None,
        notes=notes or None,
        best_for=_clean_rebuild_list(profile.get("bestFor"), limit=8),
        not_best_for=_clean_rebuild_list(profile.get("notBestFor"), limit=8),
        categories=_clean_rebuild_list(profile.get("categories"), limit=5),
    )
    return _create_advisor_build(
        payload,
        slug_override=persona_slug,
        rebuild_of_slug=persona_slug,
    )


def run_advisor_build(build_id: str) -> None:
    _build_engine().run(build_id)


def get_advisor_build(build_id: str) -> AdvisorBuildStatus | None:
    if not _STORE.job_path(build_id).exists():
        return None

    job = _STORE.read_job(build_id)
    skill_preview = _STORE.read_artifact_text(build_id, "SKILL.md")
    profile = _safe_read_artifact_json(build_id, "profile.json")
    validation_payload = _safe_read_artifact_json(build_id, "validation.json")
    sources_payload = _read_status_sources_payload(build_id)
    events = [
        AdvisorBuildEvent.model_validate(event.model_dump())
        for event in _STORE.read_events(build_id)
    ]

    validation = (
        AdvisorBuildValidation.model_validate(validation_payload)
        if validation_payload
        else None
    )
    slot_summary = _safe_read_artifact_json(build_id, "slot-summary.json")
    distillation_summary = _safe_read_artifact_json(build_id, "distillation-summary.json")
    sources = [AdvisorBuildSource.model_validate(source) for source in sources_payload]
    research_preview = _read_research_preview(build_id)
    darwin_payload = _safe_read_artifact_json(build_id, "darwin-lite.json")
    darwin_preview = (
        AdvisorBuildDarwinReport.model_validate(darwin_payload)
        if isinstance(darwin_payload, dict)
        else None
    )

    return AdvisorBuildStatus(
        id=job.id,
        status=job.status,
        name=job.name,
        slug=job.slug,
        current_step=job.current_step,
        slot_summary=slot_summary if isinstance(slot_summary, dict) else None,
        distillation_summary=(
            distillation_summary if isinstance(distillation_summary, dict) else None
        ),
        error=job.error,
        artifact_preview=skill_preview,
        profile_preview=profile if isinstance(profile, dict) else None,
        research_preview=research_preview,
        darwin_preview=darwin_preview,
        sources=sources,
        validation=validation,
        events=events,
    )


def list_advisor_build_events(build_id: str) -> list[AdvisorBuildEvent] | None:
    if not _STORE.job_path(build_id).exists():
        return None
    return [
        AdvisorBuildEvent.model_validate(event.model_dump())
        for event in _STORE.read_events(build_id)
    ]


def publish_advisor_build(build_id: str) -> AdvisorBuildPublishResponse:
    job = _STORE.read_job(build_id)
    request_payload = job.request if isinstance(job.request, dict) else {}
    rebuild_of_slug = str(request_payload.get("rebuild_of_slug") or "").strip() or None
    response = publish_advisor_artifacts(
        build_id=build_id,
        slug=job.slug,
        build_name=job.name,
        status=job.status,
        skill_path=_STORE.artifact_path(build_id, "SKILL.md"),
        profile_path=_STORE.artifact_path(build_id, "profile.json"),
        validation_payload=_STORE.read_artifact_json(build_id, "validation.json"),
        custom_examples_dir=CUSTOM_EXAMPLES_DIR,
        repo_root=REPO_ROOT,
        allow_overwrite=bool(rebuild_of_slug and rebuild_of_slug == job.slug),
    )
    _STORE.set_job_state(
        build_id,
        status="published",
        current_step="published",
    )
    _STORE.append_event(build_id, "published", "顾问已发布，并已刷新顾问列表缓存。")
    return response


def recover_pending_advisor_builds(run_inline: bool = False) -> int:
    return _build_engine().recover_pending_jobs(run_inline=run_inline)


def _build_engine() -> RuntimeEngine:
    return RuntimeEngine(
        _STORE,
        create_advisor_build_steps(
            store=_STORE,
            template_path=TEMPLATE_PATH,
            extraction_framework_path=EXTRACTION_FRAMEWORK_PATH,
            max_source_chars=MAX_SOURCE_CHARS,
        ),
    )


def _build_dir(build_id: str) -> Path:
    return _STORE.build_dir(build_id)


def _job_path(build_id: str) -> Path:
    return _STORE.job_path(build_id)


def _artifact_path(build_id: str, name: str) -> Path:
    return _STORE.artifact_path(build_id, name)


def _sources_path(build_id: str) -> Path:
    return _STORE.sources_path(build_id)


def _events_path(build_id: str) -> Path:
    return _STORE.events_path(build_id)


def _read_research_preview(build_id: str) -> AdvisorBuildResearchPreview | None:
    signals_payload = _safe_read_artifact_json(build_id, "research-signals.json")
    if not isinstance(signals_payload, dict):
        return None
    plan_payload = _safe_read_artifact_json(build_id, "research-plan.json")
    score_payload = _safe_read_artifact_json(build_id, "research-score.json")

    artifacts = [
        name
        for name in (
            "source-manifest.json",
            "slot-plan.json",
            "research-plan.json",
            "research-sources.json",
            "research-summary.md",
            "research-signals.json",
            "research-score.json",
        )
        if _STORE.artifact_path(build_id, name).exists()
    ]

    return AdvisorBuildResearchPreview(
        mode=str(signals_payload.get("mode") or "custom_or_fictional"),
        qualityTier=_normalize_research_quality_tier(signals_payload.get("qualityTier")),
        sourceCount=int(signals_payload.get("sourceCount") or 0),
        artifacts=artifacts,
        plan=plan_payload if isinstance(plan_payload, dict) else None,
        score=score_payload if isinstance(score_payload, dict) else None,
    )


def _read_status_sources_payload(build_id: str) -> list[dict[str, object]]:
    research_sources_payload = _safe_read_artifact_json(build_id, "research-sources.json")
    if isinstance(research_sources_payload, list):
        return [
            {
                "url": str(item.get("url") or "local://heuristic"),
                "title": str(item.get("title") or "").strip() or None,
                "summary": str(item.get("summary") or "无摘要"),
                "status": str(item.get("status") or "ok"),
            }
            for item in research_sources_payload
            if isinstance(item, dict)
        ]
    sources_payload = _STORE.read_sources(build_id) or []
    return sources_payload if isinstance(sources_payload, list) else []


def _safe_read_artifact_json(build_id: str, name: str) -> object:
    try:
        return _STORE.read_artifact_json(build_id, name)
    except (json.JSONDecodeError, OSError, ValueError, TypeError):
        return None


def _normalize_research_quality_tier(value: object) -> str:
    normalized = str(value or "").strip().lower()
    if normalized in {"strong", "medium", "weak"}:
        return normalized
    return "weak"


def _slugify(value: str) -> str:
    original = value.strip()
    normalized = _ascii_slugify(original)
    if len(normalized) < 3 and lazy_pinyin is not None:
        pinyin_text = " ".join(lazy_pinyin(original))
        normalized = _ascii_slugify(pinyin_text)
    normalized = normalized[:48].strip("-")
    if len(normalized) >= 3:
        return normalized
    digest = hashlib.sha1(original.encode("utf-8")).hexdigest()[:10]
    return f"advisor-{digest}"


def _make_available_slug(name: str) -> str:
    base = _slugify(name)
    candidate = base
    suffix = 2
    while get_persona(candidate):
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


def _ascii_slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).strip().lower()
    normalized = re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")
    return normalized


def _clean_rebuild_list(value: object, *, limit: int) -> list[str]:
    if not isinstance(value, list):
        return []

    cleaned: list[str] = []
    seen: set[str] = set()
    for item in value:
        candidate = str(item).strip()[:80]
        if not candidate or candidate in seen:
            continue
        cleaned.append(candidate)
        seen.add(candidate)
        if len(cleaned) >= limit:
            break
    return cleaned


def _compose_rebuild_notes(profile: dict[str, object], summary: str) -> str:
    note_parts: list[str] = []
    if summary:
        note_parts.append(f"基于现有顾问摘要继续优化：{summary}")

    existing_notes = str(profile.get("notes") or "").strip()
    if existing_notes:
        note_parts.append(existing_notes)

    return "\n".join(note_parts)[:2000]


def _normalize_rebuild_summary(summary: str) -> str:
    return summary[:240].strip()


# Compatibility wrappers for existing tests and any local scripts.
_extract_frontmatter = extract_frontmatter
_validate_skill = validate_skill
_repair_skill_markdown = repair_skill_markdown
