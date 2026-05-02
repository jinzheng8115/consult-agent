from fastapi import APIRouter

from app.advisor_router.schemas import RoutingDecision, RoutingRequest
from app.advisor_router.service import route_advisor

router = APIRouter(prefix="/api/router", tags=["advisor-router"])


@router.post("", response_model=RoutingDecision)
def create_routing_decision(request: RoutingRequest) -> RoutingDecision:
    return route_advisor(
        question=request.question,
        mode=request.mode,
        route_mode=request.routeMode,
        current_persona_slug=request.currentPersonaSlug,
        initial_persona_slug=request.initialPersonaSlug,
        switch_count=request.switchCount,
        candidate_persona_slugs=request.candidatePersonaSlugs,
        messages=request.messages,
    )
