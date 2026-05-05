from __future__ import annotations

import json
import re
import shutil
import unicodedata
from pathlib import Path

from app.personas.service import get_persona, refresh_personas

from .schemas import AdvisorBuildPublishResponse, AdvisorBuildValidation


def publish_advisor_artifacts(
    *,
    build_id: str,
    slug: str,
    build_name: str,
    status: str,
    skill_path: Path,
    profile_path: Path,
    validation_payload: object,
    custom_examples_dir: Path,
    repo_root: Path,
    allow_overwrite: bool = False,
) -> AdvisorBuildPublishResponse:
    if status not in {"needs_review", "published"}:
        raise ValueError("Advisor build is not ready to publish.")

    existing_dir = _find_existing_custom_persona_dir(slug, repo_root)
    if existing_dir is not None and status == "published":
        refresh_personas()
        return _publish_response(slug, existing_dir, repo_root)

    if not skill_path.exists() or not profile_path.exists():
        raise ValueError("Advisor build artifacts are missing.")
    if validation_payload is None:
        raise ValueError("Advisor build validation is missing.")
    validation = AdvisorBuildValidation.model_validate(validation_payload)
    if not validation.ok:
        raise ValueError("Advisor build validation failed.")

    custom_examples_dir.mkdir(parents=True, exist_ok=True)
    temp_dir = custom_examples_dir / f".{slug}-perspective.tmp-{build_id}"
    backup_dir = custom_examples_dir / f".{slug}-perspective.bak-{build_id}"
    shutil.rmtree(temp_dir, ignore_errors=True)
    shutil.rmtree(backup_dir, ignore_errors=True)
    temp_dir.mkdir(parents=True, exist_ok=False)
    try:
        shutil.copyfile(skill_path, temp_dir / "SKILL.md")
        profile_payload = json.loads(profile_path.read_text(encoding="utf-8"))
        if not isinstance(profile_payload, dict):
            raise ValueError("Advisor build profile is invalid.")
        published_profile = {
            **profile_payload,
            "name": str(profile_payload.get("name") or "").strip() or build_name,
            "slug": slug,
            "lifecycleState": str(profile_payload.get("lifecycleState") or "active"),
            "archivedAt": profile_payload.get("archivedAt"),
            "archivedReason": profile_payload.get("archivedReason"),
        }
        target_dir = _resolve_target_dir(
            slug=slug,
            profile=published_profile,
            custom_examples_dir=custom_examples_dir,
            repo_root=repo_root,
            existing_dir=existing_dir,
        )
        (temp_dir / "profile.json").write_text(
            json.dumps(published_profile, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        for artifact_name in (
            "research-summary.md",
            "research-signals.json",
            "research-sources.json",
        ):
            source = skill_path.parent / artifact_name
            if source.exists():
                shutil.copyfile(source, temp_dir / artifact_name)
        if target_dir.exists() and not allow_overwrite:
            raise FileExistsError(f"Advisor skill directory already exists: {target_dir.name}")
        if existing_dir is not None and allow_overwrite:
            existing_dir.rename(backup_dir)
        try:
            temp_dir.rename(target_dir)
        except Exception:
            if backup_dir.exists() and not target_dir.exists():
                backup_dir.rename(target_dir)
            raise
    finally:
        shutil.rmtree(backup_dir, ignore_errors=True)
        shutil.rmtree(temp_dir, ignore_errors=True)

    refresh_personas()
    return _publish_response(slug, target_dir, repo_root)


def _resolve_target_dir(
    *,
    slug: str,
    profile: dict[str, object],
    custom_examples_dir: Path,
    repo_root: Path,
    existing_dir: Path | None,
) -> Path:
    display_name = str(profile.get("name") or profile.get("displayName") or "").strip() or slug
    base = _dirify_display_name(display_name) or slug
    preferred = custom_examples_dir / f"{base}-perspective"
    if existing_dir is not None and preferred == existing_dir:
        return preferred
    if not preferred.exists() or _dir_belongs_to_slug(preferred, slug, repo_root):
        return preferred

    suffix = 2
    while True:
        candidate = custom_examples_dir / f"{base}-{suffix}-perspective"
        if not candidate.exists() or _dir_belongs_to_slug(candidate, slug, repo_root):
            return candidate
        suffix += 1


def _find_existing_custom_persona_dir(slug: str, repo_root: Path) -> Path | None:
    persona = get_persona(slug)
    if persona is None or not persona.source_path.startswith("examples/custom/"):
        return None
    return repo_root / Path(persona.source_path).parent


def _dir_belongs_to_slug(directory: Path, slug: str, repo_root: Path) -> bool:
    profile_path = directory / "profile.json"
    if profile_path.exists():
        try:
            profile = json.loads(profile_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError, TypeError, ValueError):
            profile = None
        if isinstance(profile, dict) and str(profile.get("slug") or "").strip() == slug:
            return True
    legacy_source_path = str((directory / "SKILL.md").relative_to(repo_root))
    return legacy_source_path == f"examples/custom/{slug}-perspective/SKILL.md"


def _dirify_display_name(display_name: str) -> str:
    normalized = unicodedata.normalize("NFKC", display_name).strip().lower()
    normalized = re.sub(r"[^\w]+", "-", normalized, flags=re.UNICODE)
    normalized = normalized.replace("_", "-")
    normalized = re.sub(r"-{2,}", "-", normalized).strip("-")
    return normalized[:80].strip("-")


def _publish_response(
    slug: str,
    target_dir: Path,
    repo_root: Path,
) -> AdvisorBuildPublishResponse:
    return AdvisorBuildPublishResponse(
        slug=slug,
        detail_url=f"/personas/{slug}",
        source_path=str((target_dir / "SKILL.md").relative_to(repo_root)),
    )
