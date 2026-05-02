from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, HTTPException

from .schemas import (
    AdvisorBuildCreateRequest,
    AdvisorBuildCreateResponse,
    AdvisorBuildEvent,
    AdvisorBuildPublishResponse,
    AdvisorBuildStatus,
)
from .service import (
    advisor_creation_enabled,
    create_advisor_build,
    get_advisor_build,
    list_advisor_build_events,
    publish_advisor_build,
    run_advisor_build,
)

router = APIRouter(prefix="/api/advisor-builds", tags=["advisor-builds"])


@router.post("", response_model=AdvisorBuildCreateResponse)
def create_build(
    request: AdvisorBuildCreateRequest,
    background_tasks: BackgroundTasks,
) -> AdvisorBuildCreateResponse:
    if not advisor_creation_enabled():
        raise HTTPException(
            status_code=403,
            detail="创建顾问功能未启用，请在 .env 中设置 ADVISOR_CREATION_ENABLED=true。",
        )

    response = create_advisor_build(request)
    background_tasks.add_task(run_advisor_build, response.id)
    return response


@router.get("/{build_id}", response_model=AdvisorBuildStatus)
def get_build(build_id: str) -> AdvisorBuildStatus:
    build = get_advisor_build(build_id)
    if build is None:
        raise HTTPException(status_code=404, detail="Advisor build not found")
    return build


@router.get("/{build_id}/events", response_model=list[AdvisorBuildEvent])
def get_build_events(build_id: str) -> list[AdvisorBuildEvent]:
    events = list_advisor_build_events(build_id)
    if events is None:
        raise HTTPException(status_code=404, detail="Advisor build not found")
    return events


@router.post("/{build_id}/publish", response_model=AdvisorBuildPublishResponse)
def publish_build(build_id: str) -> AdvisorBuildPublishResponse:
    if not advisor_creation_enabled():
        raise HTTPException(
            status_code=403,
            detail="创建顾问功能未启用，请在 .env 中设置 ADVISOR_CREATION_ENABLED=true。",
        )

    try:
        return publish_advisor_build(build_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Advisor build not found") from exc
    except FileExistsError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
