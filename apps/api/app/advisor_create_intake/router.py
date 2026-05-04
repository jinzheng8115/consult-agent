from fastapi import APIRouter, HTTPException

from app.advisor_builds.service import advisor_creation_enabled
from app.advisor_create_intake.schemas import (
    AdvisorCreateIntakeRequest,
    AdvisorCreateIntakeResponse,
)
from app.advisor_create_intake.service import create_intake

router = APIRouter(prefix="/api/advisor-create", tags=["advisor-create"])


@router.post("/intake", response_model=AdvisorCreateIntakeResponse)
def intake(request: AdvisorCreateIntakeRequest) -> AdvisorCreateIntakeResponse:
    if not advisor_creation_enabled():
        raise HTTPException(
            status_code=403,
            detail="创建顾问功能未启用，请在 .env 中设置 ADVISOR_CREATION_ENABLED=true。",
        )
    return create_intake(request.model_dump())
