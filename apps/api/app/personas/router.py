from fastapi import APIRouter

from .service import list_personas

router = APIRouter(prefix="/api/personas", tags=["personas"])


@router.get("")
def get_personas():
    return {"items": list_personas()}
