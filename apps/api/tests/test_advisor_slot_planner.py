from app.advisor_builds.slot_planner import build_slot_plan


def test_slot_planner_enables_all_slots_for_public_figure():
    plan = build_slot_plan(
        advisor_type="public_figure",
        request_payload={"name": "段永平"},
        source_manifest={"items": []},
    )

    assert [slot["key"] for slot in plan["slots"]] == [
        "writings",
        "conversations",
        "expression_dna",
        "external_views",
        "decisions",
        "timeline",
    ]
    assert all(slot["enabled"] is True for slot in plan["slots"])
    assert plan["localSourceCount"] == 0
