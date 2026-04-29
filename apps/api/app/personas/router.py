from fastapi import APIRouter

from .service import PersonaListResponse, list_personas

router = APIRouter(prefix="/api/personas", tags=["personas"])


@router.get("", response_model=PersonaListResponse)
def get_personas() -> PersonaListResponse:
    return PersonaListResponse(items=list_personas())
