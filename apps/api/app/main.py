from fastapi import FastAPI

from app.personas.router import router as persona_router


def create_app() -> FastAPI:
    app = FastAPI(title="Nuwa API")
    app.include_router(persona_router)
    return app


app = create_app()
