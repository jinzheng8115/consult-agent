from __future__ import annotations

import threading

from .artifacts import ArtifactStore
from .schemas import RuntimeContext, RuntimeStep


class RuntimeEngine:
    def __init__(self, store: ArtifactStore, steps: list[RuntimeStep]):
        self.store = store
        self.steps = steps

    def run(self, build_id: str) -> None:
        try:
            job = self.store.read_job(build_id)
            for step in self.steps:
                job = self.store.set_job_state(
                    build_id,
                    status="running",
                    current_step=step.name,
                )
                step.handler(RuntimeContext(build_id=build_id, job=job))
        except FileNotFoundError:
            return
        except Exception as exc:
            try:
                self.store.set_job_state(
                    build_id,
                    status="failed",
                    current_step="failed",
                    error=str(exc),
                )
                self.store.append_event(build_id, "failed", str(exc))
            except FileNotFoundError:
                return

    def recover_pending_jobs(self, run_inline: bool = False) -> int:
        recovered = 0
        for build_id in self.store.iter_pending_job_ids():
            recovered += 1
            self.store.append_event(
                build_id,
                "recovered",
                "检测到未完成任务，正在从本地记录恢复执行。",
            )
            if run_inline:
                self.run(build_id)
            else:
                thread = threading.Thread(
                    target=self.run,
                    args=(build_id,),
                    daemon=True,
                    name=f"runtime-job-{build_id}",
                )
                thread.start()
        return recovered
