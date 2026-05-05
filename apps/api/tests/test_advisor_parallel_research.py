import json
import time
from pathlib import Path

from app.advisor_builds import parallel_research as parallel_research_module
from app.advisor_builds.parallel_research import run_parallel_slot_research


def test_parallel_research_writes_slot_result_files(tmp_path: Path):
    build_dir = tmp_path / "runtime" / "ab_test"
    build_dir.mkdir(parents=True)

    result = run_parallel_slot_research(
        build_dir=build_dir,
        slot_plan={
            "slots": [
                {"key": "writings", "enabled": True},
                {"key": "timeline", "enabled": True},
            ]
        },
        source_manifest={"items": []},
        request_payload={"name": "段永平"},
    )

    assert "writings" in result["completedSlots"]
    assert "timeline" in result["completedSlots"]
    assert (build_dir / "slot-results" / "writings.json").exists()
    assert (build_dir / "slot-results" / "timeline.json").exists()


def test_parallel_research_marks_failed_slot_as_degraded(tmp_path: Path):
    build_dir = tmp_path / "runtime" / "ab_parallel_test"
    build_dir.mkdir(parents=True)

    result = run_parallel_slot_research(
        build_dir=build_dir,
        slot_plan={"slots": [{"key": "writings", "enabled": True}]},
        source_manifest={"items": []},
        request_payload={"name": "测试顾问"},
        run_slot=lambda slot, request_payload, source_manifest: (_ for _ in ()).throw(
            RuntimeError("boom")
        ),
    )

    assert result["completedSlots"] == []
    assert result["degradedSlots"] == ["writings"]


def test_parallel_research_namespaces_source_ids_across_slots(tmp_path: Path):
    build_dir = tmp_path / "runtime" / "ab_namespaced_ids"
    build_dir.mkdir(parents=True)

    def run_slot(slot, request_payload, source_manifest):
        del request_payload, source_manifest
        return {
            "slot": slot["key"],
            "status": "ok",
            "sources": [
                {
                    "id": "src_1",
                    "url": f"https://example.com/{slot['key']}",
                    "title": slot["key"],
                    "sourceType": "web",
                    "status": "ok",
                    "selected": True,
                    "summary": "summary",
                }
            ],
            "extractions": [{"sourceId": "src_1", "beliefs": [slot["key"]]}],
            "highlights": [slot["key"]],
        }

    result = run_parallel_slot_research(
        build_dir=build_dir,
        slot_plan={
            "slots": [
                {"key": "writings", "enabled": True},
                {"key": "timeline", "enabled": True},
            ]
        },
        source_manifest={"items": []},
        request_payload={"name": "段永平"},
        run_slot=run_slot,
    )

    assert result["completedSlots"] == ["writings", "timeline"]
    assert result["items"][0]["sources"][0]["id"] == "writings:src_1"
    assert result["items"][0]["extractions"][0]["sourceId"] == "writings:src_1"
    assert result["items"][1]["sources"][0]["id"] == "timeline:src_1"
    assert result["items"][1]["extractions"][0]["sourceId"] == "timeline:src_1"


def test_parallel_research_persists_degraded_payload_content(tmp_path: Path):
    build_dir = tmp_path / "runtime" / "ab_degraded_payload"
    build_dir.mkdir(parents=True)

    result = run_parallel_slot_research(
        build_dir=build_dir,
        slot_plan={"slots": [{"key": "writings", "enabled": True}]},
        source_manifest={"items": []},
        request_payload={"name": "测试顾问"},
        run_slot=lambda slot, request_payload, source_manifest: (_ for _ in ()).throw(
            RuntimeError("boom")
        ),
    )

    persisted = json.loads((build_dir / "slot-results" / "writings.json").read_text(encoding="utf-8"))
    assert result["degradedSlots"] == ["writings"]
    assert persisted["slot"] == "writings"
    assert persisted["status"] == "degraded"
    assert persisted["error"] == "boom"
    assert persisted["sources"] == []
    assert persisted["extractions"] == []


def test_parallel_research_degrades_timed_out_slot(tmp_path: Path, monkeypatch):
    build_dir = tmp_path / "runtime" / "ab_timeout"
    build_dir.mkdir(parents=True)
    monkeypatch.setattr(parallel_research_module, "_SLOT_TIMEOUT_SECONDS", 0.01)

    def run_slot(slot, request_payload, source_manifest):
        del slot, request_payload, source_manifest
        time.sleep(0.05)
        return {"slot": "writings", "status": "ok", "sources": [], "extractions": []}

    result = run_parallel_slot_research(
        build_dir=build_dir,
        slot_plan={"slots": [{"key": "writings", "enabled": True}]},
        source_manifest={"items": []},
        request_payload={"name": "测试顾问"},
        run_slot=run_slot,
    )

    persisted = json.loads((build_dir / "slot-results" / "writings.json").read_text(encoding="utf-8"))
    assert result["completedSlots"] == []
    assert result["degradedSlots"] == ["writings"]
    assert "timed out" in persisted["error"]
