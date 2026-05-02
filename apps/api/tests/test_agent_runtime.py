import pytest

from app.agent_runtime.artifacts import ArtifactStore, utc_now
from app.agent_runtime.engine import RuntimeEngine
from app.agent_runtime.schemas import RuntimeJob, RuntimeStep
from app.agent_runtime.tools import ToolRegistry


def make_job(build_id: str, status: str = "queued") -> RuntimeJob:
    return RuntimeJob(
        id=build_id,
        status=status,
        name="Runtime Test",
        slug="runtime-test",
        current_step=status,
        request={},
        created_at=utc_now(),
        updated_at=utc_now(),
    )


def test_artifact_store_rejects_paths_outside_root(tmp_path):
    store = ArtifactStore(tmp_path / "runtime")

    with pytest.raises(ValueError):
        store.write_artifact_text("job-1", "../escape.txt", "bad")


def test_artifact_store_roundtrips_events_and_pending_jobs(tmp_path):
    store = ArtifactStore(tmp_path / "runtime")
    store.create_build_dirs("job-1")
    store.write_job(make_job("job-1"))
    store.append_event("job-1", "queued", "created")

    assert store.read_events("job-1")[0].message == "created"
    assert store.iter_pending_job_ids() == ["job-1"]


def test_tool_registry_rejects_unknown_tool():
    registry = ToolRegistry()
    registry.register("echo", lambda value: value)

    assert registry.call("echo", "hello") == "hello"
    with pytest.raises(KeyError):
        registry.call("missing")


def test_runtime_engine_runs_steps_in_order(tmp_path):
    store = ArtifactStore(tmp_path / "runtime")
    store.create_build_dirs("job-1")
    store.write_job(make_job("job-1"))
    calls: list[str] = []

    engine = RuntimeEngine(
        store,
        [
            RuntimeStep(name="first", handler=lambda context: calls.append(context.job.current_step)),
            RuntimeStep(name="second", handler=lambda context: calls.append(context.job.current_step)),
        ],
    )
    engine.run("job-1")

    assert calls == ["first", "second"]
    assert store.read_job("job-1").current_step == "second"


def test_runtime_engine_marks_failed_on_step_error(tmp_path):
    store = ArtifactStore(tmp_path / "runtime")
    store.create_build_dirs("job-1")
    store.write_job(make_job("job-1"))

    def fail_step(_context):
        raise ValueError("step exploded")

    RuntimeEngine(store, [RuntimeStep(name="explode", handler=fail_step)]).run("job-1")

    job = store.read_job("job-1")
    assert job.status == "failed"
    assert job.current_step == "failed"
    assert job.error == "step exploded"
