from fastapi import APIRouter, BackgroundTasks, HTTPException
from pydantic import BaseModel, Field, field_validator

from app.advisor_builds.schemas import AdvisorBuildCreateResponse
from app.advisor_builds.service import advisor_creation_enabled, run_advisor_build

from .service import (
    PersonaDetail,
    PersonaListResponse,
    archive_persona,
    get_persona,
    list_personas,
    rebuild_persona,
    update_persona_metadata,
)

router = APIRouter(prefix="/api/personas", tags=["personas"])


class PersonaPatchRequest(BaseModel):
    name: str | None = Field(default=None, max_length=80)
    summary: str | None = Field(default=None, max_length=300)
    categories: list[str] | None = Field(default=None, max_length=5)
    bestFor: list[str] | None = Field(default=None, max_length=8)
    notBestFor: list[str] | None = Field(default=None, max_length=8)
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("name", "summary", "notes")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return value.strip() if isinstance(value, str) else value

    @field_validator("categories", "bestFor", "notBestFor")
    @classmethod
    def strip_list_items(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        return [str(item).strip() for item in value]


@router.get("", response_model=PersonaListResponse)
def get_personas() -> PersonaListResponse:
    return PersonaListResponse(items=list_personas())


@router.get("/{slug}", response_model=PersonaDetail)
def get_persona_detail(slug: str) -> PersonaDetail:
    persona = get_persona(slug)
    if persona is None:
        raise HTTPException(status_code=404, detail="Persona not found")
    return persona


@router.patch("/{slug}", response_model=PersonaDetail)
def patch_persona(slug: str, request: PersonaPatchRequest) -> PersonaDetail:
    try:
        return update_persona_metadata(slug, request.model_dump(exclude_unset=True))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Persona not found") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{slug}/rebuild", response_model=AdvisorBuildCreateResponse)
def rebuild_persona_detail(
    slug: str,
    background_tasks: BackgroundTasks,
) -> AdvisorBuildCreateResponse:
    if not advisor_creation_enabled():
        raise HTTPException(
            status_code=403,
            detail="创建顾问功能未启用，请在 .env 中设置 ADVISOR_CREATION_ENABLED=true。",
        )

    try:
        response = rebuild_persona(slug)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Persona not found") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    background_tasks.add_task(run_advisor_build, response.id)
    return response


@router.delete("/{slug}", response_model=PersonaDetail)
def delete_persona(slug: str) -> PersonaDetail:
    try:
        return archive_persona(slug)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Persona not found") from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
