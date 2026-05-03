from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel

from app.agent_runtime.artifacts import utc_now

REPO_ROOT = Path(__file__).resolve().parents[4]
EXAMPLES_DIR = REPO_ROOT / "examples"


class PersonaSummary(BaseModel):
    name: str
    slug: str
    summary: str
    editable: bool = False
    profile: dict[str, object] | None = None


class PersonaListResponse(BaseModel):
    items: list[PersonaSummary]


class PersonaDetail(BaseModel):
    name: str
    slug: str
    summary: str
    skill_name: str
    source_path: str
    editable: bool = False
    profile: dict[str, object] | None = None


def _slug_to_display_name(slug: str) -> str:
    return " ".join(part.capitalize() for part in slug.split("-"))


def _extract_description(markdown: str) -> str:
    match = re.search(r"description:\s*\|\n(?P<body>(?:\s+.*\n)+)", markdown)
    if not match:
        return ""

    lines = [
        line.strip()
        for line in match.group("body").splitlines()
        if line.strip()
    ]
    return " ".join(lines)


def _extract_title(markdown: str, fallback_slug: str) -> str:
    for line in markdown.splitlines():
        if line.startswith("# "):
            return line.removeprefix("# ").split("·", 1)[0].strip()
    return _slug_to_display_name(fallback_slug)


def _load_profile(skill_path: Path) -> dict[str, object] | None:
    profile_path = skill_path.parent / "profile.json"
    if not profile_path.exists():
        return None
    try:
        payload = json.loads(profile_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None
    return payload if isinstance(payload, dict) else None


def _profile_name(profile: dict[str, object] | None, fallback_name: str) -> str:
    if not isinstance(profile, dict):
        return fallback_name

    candidate = str(profile.get("name") or profile.get("displayName") or "").strip()
    return candidate or fallback_name


def _profile_summary(
    profile: dict[str, object] | None,
    description: str,
    fallback_summary: str,
) -> str:
    if isinstance(profile, dict):
        explicit_summary = str(profile.get("summary") or "").strip()
        if explicit_summary:
            return explicit_summary

    if description:
        return description

    if isinstance(profile, dict):
        router_summary = str(profile.get("routerSummary") or "").strip()
        if router_summary:
            return router_summary

    return fallback_summary


def _lifecycle_state(profile: dict[str, object] | None) -> str:
    if not isinstance(profile, dict):
        return "active"
    state = str(profile.get("lifecycleState") or "active").strip().lower()
    return state or "active"


def _clean_text_list(value: object, *, limit: int) -> list[str]:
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


def _persona_detail_from_skill_path(skill_path: Path) -> PersonaDetail:
    slug = skill_path.parent.name.removesuffix("-perspective")
    markdown = skill_path.read_text(encoding="utf-8")
    description = _extract_description(markdown)
    profile = _load_profile(skill_path)
    fallback_summary = f"{_slug_to_display_name(slug)} advisor"
    source_path = str(skill_path.relative_to(REPO_ROOT))
    return PersonaDetail(
        name=_profile_name(profile, _extract_title(markdown, slug)),
        slug=slug,
        summary=_profile_summary(profile, description, fallback_summary),
        skill_name=skill_path.parent.name,
        source_path=source_path,
        editable=source_path.startswith("examples/custom/"),
        profile=profile,
    )


def _ensure_editable_persona(slug: str) -> tuple[PersonaDetail, Path]:
    persona = get_persona(slug)
    if persona is None:
        raise FileNotFoundError(f"Persona not found: {slug}")
    if not persona.source_path.startswith("examples/custom/"):
        raise PermissionError("Only published custom advisors can be edited.")
    skill_path = REPO_ROOT / persona.source_path
    return persona, skill_path.parent


def _read_profile_for_edit(persona_dir: Path) -> dict[str, object]:
    profile_path = persona_dir / "profile.json"
    if not profile_path.exists():
        return {}
    try:
        payload = json.loads(profile_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError("Persona profile is invalid.") from exc
    if not isinstance(payload, dict):
        raise ValueError("Persona profile is invalid.")
    return payload


def _write_profile(persona_dir: Path, profile: dict[str, object]) -> None:
    profile_path = persona_dir / "profile.json"
    profile_path.write_text(
        json.dumps(profile, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


@lru_cache(maxsize=2)
def load_personas(include_archived: bool = True) -> list[PersonaDetail]:
    personas: list[PersonaDetail] = []
    for skill_path in sorted(EXAMPLES_DIR.glob("**/SKILL.md")):
        persona = _persona_detail_from_skill_path(skill_path)
        if not include_archived and _lifecycle_state(persona.profile) == "archived":
            continue
        personas.append(persona)
    return personas


def list_personas() -> list[PersonaSummary]:
    return [
        PersonaSummary(
            name=item.name,
            slug=item.slug,
            summary=item.summary,
            editable=item.editable,
            profile=item.profile,
        )
        for item in load_personas(include_archived=False)
    ]


def get_persona(slug: str, *, include_archived: bool = True) -> PersonaDetail | None:
    return next(
        (item for item in load_personas(include_archived=include_archived) if item.slug == slug),
        None,
    )


def update_persona_metadata(slug: str, payload: dict[str, object]) -> PersonaDetail:
    persona, persona_dir = _ensure_editable_persona(slug)
    profile = _read_profile_for_edit(persona_dir)

    if "name" in payload:
        profile["name"] = str(payload.get("name") or "").strip()[:80] or persona.name
    if "summary" in payload:
        summary = str(payload.get("summary") or "").strip()[:300]
        profile["summary"] = summary
        profile["routerSummary"] = summary or profile.get("routerSummary") or persona.summary
    if "categories" in payload:
        profile["categories"] = _clean_text_list(payload.get("categories"), limit=5)
    if "bestFor" in payload:
        profile["bestFor"] = _clean_text_list(payload.get("bestFor"), limit=8)
    if "notBestFor" in payload:
        profile["notBestFor"] = _clean_text_list(payload.get("notBestFor"), limit=8)
    if "notes" in payload:
        profile["notes"] = str(payload.get("notes") or "").strip()[:2000]

    profile["lifecycleState"] = str(profile.get("lifecycleState") or "active")
    profile.setdefault("archivedAt", None)
    profile.setdefault("archivedReason", None)

    _write_profile(persona_dir, profile)
    refresh_personas()
    updated = get_persona(slug)
    if updated is None:
        raise FileNotFoundError(f"Persona not found after update: {slug}")
    return updated


def rebuild_persona(slug: str):
    from app.advisor_builds.service import create_rebuild_advisor_build

    _, _ = _ensure_editable_persona(slug)
    return create_rebuild_advisor_build(slug)


def archive_persona(slug: str) -> PersonaDetail:
    _, persona_dir = _ensure_editable_persona(slug)
    profile = _read_profile_for_edit(persona_dir)
    if _lifecycle_state(profile) != "archived":
        profile["lifecycleState"] = "archived"
        profile["archivedAt"] = utc_now()
    profile["archivedReason"] = str(profile.get("archivedReason") or "manual_archive")

    _write_profile(persona_dir, profile)
    refresh_personas()
    archived = get_persona(slug)
    if archived is None:
        raise FileNotFoundError(f"Persona not found after archive: {slug}")
    return archived


def refresh_personas() -> None:
    load_personas.cache_clear()
