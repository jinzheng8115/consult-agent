from __future__ import annotations


def distill_slot_results(
    advisor_type: str,
    slot_results: dict[str, dict[str, object]],
) -> dict[str, object]:
    del advisor_type
    return {
        "coreMentalModels": unique_highlights(
            slot_results,
            keys=["writings", "decisions", "external_views"],
            limit=5,
        ),
        "decisionHeuristics": unique_highlights(
            slot_results,
            keys=["decisions", "conversations"],
            limit=6,
        ),
        "voiceProfile": unique_highlights(
            slot_results,
            keys=["expression_dna", "conversations"],
            limit=4,
        ),
        "boundaryNotes": unique_highlights(
            slot_results,
            keys=["external_views", "writings"],
            limit=4,
        ),
    }


def unique_highlights(
    slot_results: dict[str, dict[str, object]],
    *,
    keys: list[str],
    limit: int,
) -> list[str]:
    highlights: list[str] = []
    seen: set[str] = set()
    for key in keys:
        slot_payload = slot_results.get(key)
        if not isinstance(slot_payload, dict):
            continue
        raw_highlights = slot_payload.get("highlights")
        if not isinstance(raw_highlights, list):
            continue
        for item in raw_highlights:
            candidate = str(item).strip()
            normalized = candidate.casefold()
            if not candidate or normalized in seen:
                continue
            seen.add(normalized)
            highlights.append(candidate)
            if len(highlights) >= limit:
                return highlights
    return highlights
