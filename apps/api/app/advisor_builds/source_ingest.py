from __future__ import annotations

import json
from pathlib import Path

from .source_store import REPO_ROOT, SOURCE_UPLOAD_DIR


def build_source_manifest(
    request_payload: dict[str, object],
    *,
    max_text_chars: int | None = None,
) -> dict[str, object]:
    source_texts = request_payload.get("source_texts", [])
    reference_urls = request_payload.get("reference_urls", [])
    source_ids = request_payload.get("source_ids", [])
    return {
        "items": [
            *[
                {"kind": "source_text", "text": str(text), "priority": 2}
                for text in source_texts
                if isinstance(source_texts, list) and str(text).strip()
            ],
            *[
                {"kind": "reference_url", "url": str(url), "priority": 3}
                for url in reference_urls
                if isinstance(reference_urls, list) and str(url).strip()
            ],
            *load_uploaded_source_items(source_ids, max_text_chars=max_text_chars),
        ]
    }


def load_uploaded_source_items(
    source_ids: object,
    *,
    max_text_chars: int | None = None,
) -> list[dict[str, object]]:
    if not isinstance(source_ids, list):
        return []

    items: list[dict[str, object]] = []
    for raw_source_id in source_ids:
        source_id = str(raw_source_id).strip()
        if not source_id:
            continue
        manifest_path = SOURCE_UPLOAD_DIR / source_id / "manifest.json"
        try:
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, OSError, json.JSONDecodeError, TypeError, ValueError):
            items.append(
                {
                    "kind": "uploaded_file",
                    "sourceId": source_id,
                    "priority": 1,
                    "status": "missing",
                }
            )
            continue

        if not isinstance(payload, dict):
            items.append(
                {
                    "kind": "uploaded_file",
                    "sourceId": source_id,
                    "priority": 1,
                    "status": "invalid_manifest",
                }
            )
            continue

        resolved_path = _resolve_uploaded_path(payload.get("path"))
        text = _read_uploaded_text(resolved_path, max_text_chars=max_text_chars)
        items.append(
            {
                "kind": str(payload.get("kind") or "uploaded_file"),
                "sourceId": source_id,
                "filename": str(payload.get("filename") or "").strip() or None,
                "contentType": str(payload.get("contentType") or "").strip() or None,
                "path": str(payload.get("path") or "").strip() or None,
                "text": text,
                "priority": 1,
                "status": "ok" if resolved_path and text else "unreadable",
            }
        )

    return items


def _resolve_uploaded_path(raw_path: object) -> Path | None:
    candidate = str(raw_path or "").strip()
    if not candidate:
        return None
    path = (REPO_ROOT / candidate).resolve()
    if path != REPO_ROOT and REPO_ROOT not in path.parents:
        return None
    return path


def _read_uploaded_text(
    path: Path | None,
    *,
    max_text_chars: int | None = None,
) -> str | None:
    if path is None or not path.exists() or not path.is_file():
        return None
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if isinstance(max_text_chars, int) and max_text_chars > 0:
        return text[:max_text_chars]
    return text
