from __future__ import annotations

import json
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
    allow_overwrite: bool = False,
) -> AdvisorBuildPublishResponse:
    if status not in {"needs_review", "published"}:
        raise ValueError("Advisor build is not ready to publish.")

    target_dir = custom_examples_dir / f"{slug}-perspective"
    if target_dir.exists() and status == "published":
        refresh_personas()
        return _publish_response(slug, target_dir, repo_root)
    if target_dir.exists() and not allow_overwrite:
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
            "lifecycleState": str(profile_payload.get("lifecycleState") or "active"),
            "archivedAt": profile_payload.get("archivedAt"),
            "archivedReason": profile_payload.get("archivedReason"),
        }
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
        if target_dir.exists() and allow_overwrite:
            target_dir.rename(backup_dir)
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
