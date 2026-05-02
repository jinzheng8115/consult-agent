from __future__ import annotations

import shutil
from pathlib import Path

from app.personas.service import refresh_personas

from .schemas import AdvisorBuildPublishResponse, AdvisorBuildValidation


def publish_advisor_artifacts(
    *,
    build_id: str,
    slug: str,
    status: str,
    skill_path: Path,
    profile_path: Path,
    validation_payload: object,
    custom_examples_dir: Path,
    repo_root: Path,
) -> AdvisorBuildPublishResponse:
    if status not in {"needs_review", "published"}:
        raise ValueError("Advisor build is not ready to publish.")

    target_dir = custom_examples_dir / f"{slug}-perspective"
    if target_dir.exists() and status == "published":
        refresh_personas()
        return _publish_response(slug, target_dir, repo_root)
    if target_dir.exists():
        raise FileExistsError(f"Advisor slug already exists: {slug}")

    if not skill_path.exists() or not profile_path.exists():
        raise ValueError("Advisor build artifacts are missing.")
    if validation_payload is None:
        raise ValueError("Advisor build validation is missing.")
    validation = AdvisorBuildValidation.model_validate(validation_payload)
    if not validation.ok:
        raise ValueError("Advisor build validation failed.")

    custom_examples_dir.mkdir(parents=True, exist_ok=True)
    temp_dir = custom_examples_dir / f".{slug}-perspective.tmp-{build_id}"
    shutil.rmtree(temp_dir, ignore_errors=True)
    temp_dir.mkdir(parents=True, exist_ok=False)
    try:
        shutil.copyfile(skill_path, temp_dir / "SKILL.md")
        shutil.copyfile(profile_path, temp_dir / "profile.json")
        temp_dir.rename(target_dir)
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)

    refresh_personas()
    return _publish_response(slug, target_dir, repo_root)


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
