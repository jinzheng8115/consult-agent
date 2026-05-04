from fastapi import APIRouter

from app.advisor_create_intake.schemas import (
    AdvisorCreateIntakeRequest,
    AdvisorCreateIntakeResponse,
)
from app.advisor_create_intake.service import create_intake

router = APIRouter(prefix="/api/advisor-create", tags=["advisor-create"])


@router.post("/intake", response_model=AdvisorCreateIntakeResponse)
def intake(request: AdvisorCreateIntakeRequest) -> AdvisorCreateIntakeResponse:
    return create_intake(request.model_dump())
