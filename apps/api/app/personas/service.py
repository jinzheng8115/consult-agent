from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

from pydantic import BaseModel

REPO_ROOT = Path(__file__).resolve().parents[4]
EXAMPLES_DIR = REPO_ROOT / "examples"


class PersonaSummary(BaseModel):
    name: str
    slug: str
    summary: str


class PersonaListResponse(BaseModel):
    items: list[PersonaSummary]


class PersonaDetail(BaseModel):
    name: str
    slug: str
    summary: str
    skill_name: str
    source_path: str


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


@lru_cache(maxsize=1)
def load_personas() -> list[PersonaDetail]:
    personas: list[PersonaDetail] = []
    for skill_path in sorted(EXAMPLES_DIR.glob("*/SKILL.md")):
        slug = skill_path.parent.name.removesuffix("-perspective")
        markdown = skill_path.read_text(encoding="utf-8")
        description = _extract_description(markdown)
        personas.append(
            PersonaDetail(
                name=_extract_title(markdown, slug),
                slug=slug,
                summary=description or f"{_slug_to_display_name(slug)} advisor",
                skill_name=skill_path.parent.name,
                source_path=str(skill_path.relative_to(REPO_ROOT)),
            )
        )
    return personas


def list_personas() -> list[PersonaSummary]:
    return [
        PersonaSummary(name=item.name, slug=item.slug, summary=item.summary)
        for item in load_personas()
    ]


def get_persona(slug: str) -> PersonaDetail | None:
    return next((item for item in load_personas() if item.slug == slug), None)
