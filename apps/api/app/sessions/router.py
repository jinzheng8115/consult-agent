from fastapi import APIRouter

from .service import SessionListResponse, list_sessions

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.get("", response_model=SessionListResponse)
def get_sessions() -> SessionListResponse:
    return SessionListResponse(items=list_sessions())
