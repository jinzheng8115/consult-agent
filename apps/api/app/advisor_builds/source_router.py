from __future__ import annotations

from fastapi import APIRouter, File, UploadFile

from .source_store import store_uploaded_source


router = APIRouter(prefix="/api/advisor-sources", tags=["advisor-sources"])


@router.post("/upload")
async def upload_advisor_sources(file: UploadFile = File(...)) -> dict[str, object]:
    payload = store_uploaded_source(
        filename=file.filename or "uploaded.txt",
        content=await file.read(),
        content_type=file.content_type or "application/octet-stream",
    )
    return {"items": [payload]}
