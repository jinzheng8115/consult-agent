from fastapi import APIRouter

from .service import list_sessions

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.get("")
def get_sessions():
    return {"items": list_sessions()}
