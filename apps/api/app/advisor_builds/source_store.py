from __future__ import annotations

import json
import uuid
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[4]
SOURCE_UPLOAD_DIR = REPO_ROOT / "runtime" / "advisor-sources"


def store_uploaded_source(
    filename: str,
    content: bytes,
    content_type: str,
) -> dict[str, object]:
    safe_filename = Path(filename or "uploaded.txt").name or "uploaded.txt"
    source_id = f"src_{uuid.uuid4().hex[:12]}"
    target_dir = SOURCE_UPLOAD_DIR / source_id
    target_dir.mkdir(parents=True, exist_ok=False)
    target_path = target_dir / safe_filename
    target_path.write_bytes(content)
    manifest = {
        "sourceId": source_id,
        "kind": "uploaded_file",
        "filename": safe_filename,
        "contentType": content_type,
        "path": str(target_path.relative_to(REPO_ROOT)),
    }
    (target_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifest
