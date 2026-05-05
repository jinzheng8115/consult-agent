from app.advisor_builds.distillation import distill_slot_results


def test_distill_slot_results_builds_core_models_summary():
    summary = distill_slot_results(
        advisor_type="public_figure",
        slot_results={
            "writings": {"highlights": ["长期主义", "能力圈"]},
            "decisions": {"highlights": ["重视长期回报"]},
            "expression_dna": {"highlights": ["克制", "直接"]},
        },
    )

    assert summary["coreMentalModels"] == ["长期主义", "能力圈", "重视长期回报"]
    assert summary["decisionHeuristics"] == ["重视长期回报"]
    assert summary["voiceProfile"] == ["克制", "直接"]
    assert summary["boundaryNotes"] == ["长期主义", "能力圈"]
