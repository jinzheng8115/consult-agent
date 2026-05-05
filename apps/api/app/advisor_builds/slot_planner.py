from __future__ import annotations


ALL_SLOTS = [
    "writings",
    "conversations",
    "expression_dna",
    "external_views",
    "decisions",
    "timeline",
]


def build_slot_plan(
    advisor_type: str,
    request_payload: dict[str, object],
    source_manifest: dict[str, object],
) -> dict[str, object]:
    del request_payload

    if advisor_type == "public_figure":
        enabled = ALL_SLOTS
    elif advisor_type == "known_topic_or_brand":
        enabled = [
            "writings",
            "conversations",
            "expression_dna",
            "external_views",
            "decisions",
            "timeline",
        ]
    else:
        enabled = ["writings", "conversations", "expression_dna", "decisions"]
    items = source_manifest.get("items", [])
    return {
        "advisorType": advisor_type,
        "slots": [{"key": slot, "enabled": slot in enabled} for slot in ALL_SLOTS],
        "localSourceCount": len(items) if isinstance(items, list) else 0,
    }
