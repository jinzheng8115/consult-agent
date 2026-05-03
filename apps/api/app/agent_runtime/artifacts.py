from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from pathlib import PurePath
from typing import Any

from .schemas import RuntimeEvent, RuntimeJob


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


class ArtifactStore:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def build_dir(self, build_id: str) -> Path:
        return self._safe_path(build_id)

    def job_path(self, build_id: str) -> Path:
        return self.build_dir(build_id) / "job.json"

    def artifact_path(self, build_id: str, name: str) -> Path:
        return self._safe_path(build_id, "artifacts", name)

    def sources_path(self, build_id: str) -> Path:
        return self._safe_path(build_id, "sources", "sources.json")

    def events_path(self, build_id: str) -> Path:
        return self._safe_path(build_id, "logs", "events.jsonl")

    def create_build_dirs(self, build_id: str) -> None:
        self.build_dir(build_id).mkdir(parents=True, exist_ok=False)
        (self.build_dir(build_id) / "artifacts").mkdir()
        (self.build_dir(build_id) / "sources").mkdir()
        (self.build_dir(build_id) / "logs").mkdir()

    def write_job(self, job: RuntimeJob | dict[str, object]) -> RuntimeJob:
        runtime_job = job if isinstance(job, RuntimeJob) else RuntimeJob.model_validate(job)
        self._write_json(self.job_path(runtime_job.id), runtime_job.model_dump())
        return runtime_job

    def read_job(self, build_id: str) -> RuntimeJob:
        path = self.job_path(build_id)
        if not path.exists():
            raise FileNotFoundError(f"Runtime job not found: {build_id}")
        return RuntimeJob.model_validate(json.loads(path.read_text(encoding="utf-8")))

    def set_job_state(
        self,
        build_id: str,
        *,
        status: str,
        current_step: str,
        error: str | None = None,
    ) -> RuntimeJob:
        job = self.read_job(build_id)
        updated = job.model_copy(
            update={
                "status": status,
                "current_step": current_step,
                "error": error,
                "updated_at": utc_now(),
            }
        )
        return self.write_job(updated)

    def write_artifact_text(self, build_id: str, name: str, content: str) -> None:
        self._write_text(self.artifact_path(build_id, name), content)

    def read_artifact_text(self, build_id: str, name: str) -> str | None:
        path = self.artifact_path(build_id, name)
        return path.read_text(encoding="utf-8") if path.exists() else None

    def write_artifact_json(self, build_id: str, name: str, payload: Any) -> None:
        self._write_json(self.artifact_path(build_id, name), payload)

    def read_artifact_json(self, build_id: str, name: str) -> Any | None:
        path = self.artifact_path(build_id, name)
        if not path.exists():
            return None
        return json.loads(path.read_text(encoding="utf-8"))

    def write_sources(self, build_id: str, payload: Any) -> None:
        self._write_json(self.sources_path(build_id), payload)

    def read_sources(self, build_id: str) -> Any:
        path = self.sources_path(build_id)
        if not path.exists():
            return []
        return json.loads(path.read_text(encoding="utf-8"))

    def append_event(self, build_id: str, step: str, message: str) -> RuntimeEvent:
        event = RuntimeEvent(at=utc_now(), step=step, message=message)
        path = self.events_path(build_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event.model_dump(), ensure_ascii=False) + "\n")
        return event

    def read_events(self, build_id: str) -> list[RuntimeEvent]:
        path = self.events_path(build_id)
        if not path.exists():
            return []
        return [
            RuntimeEvent.model_validate(json.loads(line))
            for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]

    def iter_pending_job_ids(self) -> list[str]:
        if not self.root.exists():
            return []

        build_ids: list[str] = []
        for job_path in sorted(self.root.glob("*/job.json")):
            build_id = job_path.parent.name
            try:
                job = RuntimeJob.model_validate(
                    json.loads(job_path.read_text(encoding="utf-8"))
                )
            except (OSError, json.JSONDecodeError, ValueError):
                continue
            if job.id != build_id:
                continue
            if job.status in {"queued", "running"}:
                build_ids.append(build_id)
        return build_ids

    def _safe_path(self, *parts: str) -> Path:
        for part in parts:
            parsed = PurePath(part)
            if parsed.is_absolute() or ".." in parsed.parts:
                raise ValueError("Runtime artifact path escapes runtime root.")
        candidate = self.root.joinpath(*parts).resolve()
        if candidate != self.root and self.root not in candidate.parents:
            raise ValueError("Runtime artifact path escapes runtime root.")
        return candidate

    def _write_json(self, path: Path, payload: Any) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _write_text(self, path: Path, content: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
