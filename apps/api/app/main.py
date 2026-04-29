from fastapi import FastAPI

from app.personas.router import router as persona_router

app = FastAPI(title="Nuwa API")
app.include_router(persona_router)
