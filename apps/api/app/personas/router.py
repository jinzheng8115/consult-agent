from fastapi import APIRouter, HTTPException

from .service import PersonaDetail, PersonaListResponse, get_persona, list_personas

router = APIRouter(prefix="/api/personas", tags=["personas"])


@router.get("", response_model=PersonaListResponse)
def get_personas() -> PersonaListResponse:
    return PersonaListResponse(items=list_personas())


@router.get("/{slug}", response_model=PersonaDetail)
def get_persona_detail(slug: str) -> PersonaDetail:
    persona = get_persona(slug)
    if persona is None:
        raise HTTPException(status_code=404, detail="Persona not found")
    return persona
