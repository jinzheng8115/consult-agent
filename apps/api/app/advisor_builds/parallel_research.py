from __future__ import annotations

import json
from concurrent.futures import FIRST_COMPLETED
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor, wait
from pathlib import Path

from .research_executor import run_slot_research

_SLOT_TIMEOUT_SECONDS = 30


def run_parallel_slot_research(
    *,
    build_dir: Path | None = None,
    build_id: str | None = None,
    slot_plan: dict[str, object],
    source_manifest: dict[str, object],
    request_payload: dict[str, object],
    run_slot: Callable[[dict[str, object], dict[str, object], dict[str, object]], dict[str, object]]
    | None = None,
) -> dict[str, object]:
    resolved_build_dir = _resolve_build_dir(build_dir=build_dir, build_id=build_id)
    enabled_slots = _enabled_slots(slot_plan)
    slot_runner = run_slot or run_slot_research

    if not enabled_slots:
        return {"completedSlots": [], "degradedSlots": [], "items": []}

    slot_payloads: dict[str, dict[str, object]] = {}
    slot_statuses: dict[str, str] = {}
    max_workers = min(6, len(enabled_slots))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_map = {
            executor.submit(slot_runner, slot, request_payload, source_manifest): slot
            for slot in enabled_slots
        }
        pending = set(future_map)
        while pending:
            done, pending = wait(
                pending,
                timeout=_SLOT_TIMEOUT_SECONDS,
                return_when=FIRST_COMPLETED,
            )
            if not done:
                for future in pending:
                    slot = future_map[future]
                    slot_key = str(slot.get("key") or "").strip()
                    future.cancel()
                    degraded_payload = {
                        "slot": slot_key,
                        "status": "degraded",
                        "error": f"slot timed out after {_SLOT_TIMEOUT_SECONDS}s",
                        "highlights": [],
                        "sources": [],
                        "extractions": [],
                    }
                    write_slot_result(resolved_build_dir, slot_key, degraded_payload)
                    slot_payloads[slot_key] = degraded_payload
                    slot_statuses[slot_key] = "degraded"
                break

            for future in done:
                slot = future_map[future]
                slot_key = str(slot.get("key") or "").strip()
                try:
                    payload = future.result()
                    normalized_payload = _normalize_slot_payload(slot_key, payload, degraded=False)
                    write_slot_result(resolved_build_dir, slot_key, normalized_payload)
                    slot_payloads[slot_key] = normalized_payload
                    slot_statuses[slot_key] = "completed"
                except Exception as exc:
                    degraded_payload = {
                        "slot": slot_key,
                        "status": "degraded",
                        "error": str(exc),
                        "highlights": [],
                        "sources": [],
                        "extractions": [],
                    }
                    write_slot_result(resolved_build_dir, slot_key, degraded_payload)
                    slot_payloads[slot_key] = degraded_payload
                    slot_statuses[slot_key] = "degraded"

    completed_slots = [
        str(slot.get("key") or "").strip()
        for slot in enabled_slots
        if slot_statuses.get(str(slot.get("key") or "").strip()) == "completed"
    ]
    degraded_slots = [
        str(slot.get("key") or "").strip()
        for slot in enabled_slots
        if slot_statuses.get(str(slot.get("key") or "").strip()) == "degraded"
    ]

    return {
        "completedSlots": completed_slots,
        "degradedSlots": degraded_slots,
        "items": [slot_payloads[slot_key] for slot_key in completed_slots + degraded_slots],
    }


def write_slot_result(build_dir: Path, slot_key: str, payload: dict[str, object]) -> None:
    path = build_dir / "slot-results" / f"{slot_key}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _resolve_build_dir(*, build_dir: Path | None, build_id: str | None) -> Path:
    if build_dir is not None:
        return build_dir
    normalized_build_id = str(build_id or "").strip()
    if not normalized_build_id:
        raise ValueError("build_dir or build_id is required.")
    return Path.cwd() / "runtime" / normalized_build_id


def _enabled_slots(slot_plan: dict[str, object]) -> list[dict[str, object]]:
    raw_slots = slot_plan.get("slots")
    if not isinstance(raw_slots, list):
        return []
    return [
        slot
        for slot in raw_slots
        if isinstance(slot, dict) and slot.get("enabled") and str(slot.get("key") or "").strip()
    ]


def _normalize_slot_payload(
    slot_key: str,
    payload: dict[str, object],
    *,
    degraded: bool,
) -> dict[str, object]:
    normalized_payload = payload if isinstance(payload, dict) else {}
    status = "degraded" if degraded else str(normalized_payload.get("status") or "ok")
    sources, extractions = _namespace_slot_result_ids(
        slot_key,
        normalized_payload.get("sources"),
        normalized_payload.get("extractions"),
    )
    highlights = normalized_payload.get("highlights")
    return {
        "slot": slot_key,
        "status": status,
        "sources": sources,
        "extractions": extractions,
        "highlights": highlights if isinstance(highlights, list) else [],
        **{
            key: value
            for key, value in normalized_payload.items()
            if key not in {"slot", "status", "sources", "extractions", "highlights"}
        },
    }


def _namespace_slot_result_ids(
    slot_key: str,
    sources: object,
    extractions: object,
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    id_map: dict[str, str] = {}
    normalized_sources: list[dict[str, object]] = []
    if isinstance(sources, list):
        for source in sources:
            if not isinstance(source, dict):
                continue
            raw_id = str(source.get("id") or "").strip()
            namespaced_id = f"{slot_key}:{raw_id}" if raw_id else ""
            updated_source = dict(source)
            if namespaced_id:
                updated_source["id"] = namespaced_id
                id_map[raw_id] = namespaced_id
            normalized_sources.append(updated_source)

    normalized_extractions: list[dict[str, object]] = []
    if isinstance(extractions, list):
        for extraction in extractions:
            if not isinstance(extraction, dict):
                continue
            updated_extraction = dict(extraction)
            raw_source_id = str(updated_extraction.get("sourceId") or "").strip()
            if raw_source_id and raw_source_id in id_map:
                updated_extraction["sourceId"] = id_map[raw_source_id]
            normalized_extractions.append(updated_extraction)

    return normalized_sources, normalized_extractions
