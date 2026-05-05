import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.advisor_create_intake.router import router as advisor_create_intake_router
from app.advisor_router.router import router as advisor_router
from app.advisor_builds.router import router as advisor_builds_router
from app.advisor_builds.source_router import router as advisor_sources_router
from app.advisor_builds.service import recover_pending_advisor_builds
from app.chat.router import router as chat_router
from app.personas.router import router as persona_router
from app.sessions.router import router as sessions_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    del app
    recover_pending_advisor_builds()
    yield


def _cors_allow_origins() -> list[str]:
    configured = os.getenv("CORS_ALLOW_ORIGINS", "").strip()
    if configured:
        return [origin.strip() for origin in configured.split(",") if origin.strip()]

    return [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://0.0.0.0:3000",
    ]


def _cors_allow_origin_regex() -> str | None:
    configured = os.getenv("CORS_ALLOW_ORIGIN_REGEX", "").strip()
    if configured:
        return configured
    if os.getenv("CORS_ALLOW_ORIGINS", "").strip():
        return None
    return r"^http://(localhost|127\.0\.0\.1|0\.0\.0\.0|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[0-1])\.\d+\.\d+):3000$"


def create_app() -> FastAPI:
    app = FastAPI(title="AI Consult API", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_allow_origins(),
        allow_origin_regex=_cors_allow_origin_regex(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(persona_router)
    app.include_router(advisor_create_intake_router)
    app.include_router(advisor_router)
    app.include_router(advisor_builds_router)
    app.include_router(advisor_sources_router)
    app.include_router(chat_router)
    app.include_router(sessions_router)
    return app


app = create_app()
