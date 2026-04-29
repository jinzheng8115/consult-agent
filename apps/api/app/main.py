from fastapi import FastAPI

from app.chat.router import router as chat_router
from app.personas.router import router as persona_router
from app.sessions.router import router as sessions_router


def create_app() -> FastAPI:
    app = FastAPI(title="Nuwa API")
    app.include_router(persona_router)
    app.include_router(chat_router)
    app.include_router(sessions_router)
    return app


app = create_app()
