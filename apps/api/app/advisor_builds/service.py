from __future__ import annotations

import hashlib
import re
import uuid
from pathlib import Path

from app.agent_runtime.artifacts import ArtifactStore, utc_now
from app.agent_runtime.engine import RuntimeEngine
from app.agent_runtime.schemas import RuntimeJob
from app.llm.client import get_setting
from app.personas.service import get_persona

from .publisher import publish_advisor_artifacts
from .schemas import (
    AdvisorBuildCreateRequest,
    AdvisorBuildCreateResponse,
    AdvisorBuildEvent,
    AdvisorBuildPublishResponse,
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
    build_id = f"ab_{uuid.uuid4().hex[:12]}"
    slug = _make_available_slug(payload.name)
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
                "best_for": payload.best_for,
                "not_best_for": payload.not_best_for,
                "categories": payload.categories,
            },
            created_at=now,
            updated_at=now,
        )
    )
    _STORE.append_event(build_id, "queued", "顾问创建任务已建立。")
    return AdvisorBuildCreateResponse(id=build_id, status="queued", slug=slug)


def run_advisor_build(build_id: str) -> None:
    _build_engine().run(build_id)


def get_advisor_build(build_id: str) -> AdvisorBuildStatus | None:
    if not _STORE.job_path(build_id).exists():
        return None

    job = _STORE.read_job(build_id)
    skill_preview = _STORE.read_artifact_text(build_id, "SKILL.md")
    profile = _STORE.read_artifact_json(build_id, "profile.json")
    validation_payload = _STORE.read_artifact_json(build_id, "validation.json")
    sources_payload = _STORE.read_sources(build_id) or []
    events = [
        AdvisorBuildEvent.model_validate(event.model_dump())
        for event in _STORE.read_events(build_id)
    ]

    validation = (
        AdvisorBuildValidation.model_validate(validation_payload)
        if validation_payload
        else None
    )
    sources = [AdvisorBuildSource.model_validate(source) for source in sources_payload]

    return AdvisorBuildStatus(
        id=job.id,
        status=job.status,
        name=job.name,
        slug=job.slug,
        current_step=job.current_step,
        error=job.error,
        artifact_preview=skill_preview,
        profile_preview=profile if isinstance(profile, dict) else None,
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
    response = publish_advisor_artifacts(
        build_id=build_id,
        slug=job.slug,
        status=job.status,
        skill_path=_STORE.artifact_path(build_id, "SKILL.md"),
        profile_path=_STORE.artifact_path(build_id, "profile.json"),
        validation_payload=_STORE.read_artifact_json(build_id, "validation.json"),
        custom_examples_dir=CUSTOM_EXAMPLES_DIR,
        repo_root=REPO_ROOT,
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


def _slugify(value: str) -> str:
    original = value.strip()
    normalized = original.lower()
    normalized = re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")
    normalized = normalized[:48].strip("-")
    if len(normalized) >= 3:
        return normalized
    digest = hashlib.sha1(original.encode("utf-8")).hexdigest()[:10]
    return f"advisor-{digest}"


def _make_available_slug(name: str) -> str:
    base = _slugify(name)
    candidate = base
    suffix = 2
    while get_persona(candidate) or (
        CUSTOM_EXAMPLES_DIR / f"{candidate}-perspective"
    ).exists():
        candidate = f"{base}-{suffix}"
        suffix += 1
    return candidate


# Compatibility wrappers for existing tests and any local scripts.
_extract_frontmatter = extract_frontmatter
_validate_skill = validate_skill
_repair_skill_markdown = repair_skill_markdown
