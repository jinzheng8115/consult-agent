from __future__ import annotations

from typing import Literal

from .research import ResearchMode, classify_advisor_request


PlannerAdvisorType = Literal["public_figure", "topic_advisor", "custom_or_fictional"]

_COMMON_SLOTS = [
    "boundaries",
    "best_fit_questions",
    "not_best_fit_questions",
]


def build_research_plan(request_payload: dict[str, object]) -> dict[str, object]:
    mode = classify_advisor_request(request_payload)
    advisor_type = _advisor_type_from_mode(mode)

    if advisor_type == "public_figure":
        return {
            "advisorType": advisor_type,
            "slots": [
                "identity",
                "signature_beliefs",
                "decision_patterns",
                "expression_style",
                "notable_cases",
                *_COMMON_SLOTS,
            ],
            "publicWebEnabled": True,
            "sourceTypes": [
                "first_party_pages",
                "interviews",
                "talks",
                "reputable_profiles",
                "long_form_articles",
            ],
            "retrievalBudget": {
                "maxSources": 6,
                "maxFetchChars": 12000,
                "perSourceCharBudget": 4000,
            },
            "stopConditions": {
                "maxSources": 6,
                "targetCoverageSlots": 4,
                "minHighConfidenceSources": 2,
            },
        }

    if advisor_type == "topic_advisor":
        return {
            "advisorType": advisor_type,
            "slots": [
                "frameworks",
                "problem_taxonomy",
                "methods",
                "examples",
                "tone",
                *_COMMON_SLOTS,
            ],
            "publicWebEnabled": True,
            "sourceTypes": [
                "official_documentation",
                "canonical_frameworks",
                "method_explainers",
                "reputable_education",
                "practical_guides",
            ],
            "retrievalBudget": {
                "maxSources": 5,
                "maxFetchChars": 12000,
                "perSourceCharBudget": 3500,
            },
            "stopConditions": {
                "maxSources": 5,
                "targetCoverageSlots": 4,
                "minHighConfidenceSources": 2,
            },
        }

    return {
        "advisorType": "custom_or_fictional",
        "slots": [
            "identity",
            "operating_principles",
            "tone",
            *_COMMON_SLOTS,
        ],
        "publicWebEnabled": False,
        "sourceTypes": [
            "user_notes",
            "user_references",
            "provided_examples",
        ],
        "retrievalBudget": {
            "maxSources": 3,
            "maxFetchChars": 8000,
            "perSourceCharBudget": 3000,
        },
        "stopConditions": {
            "maxSources": 3,
            "targetCoverageSlots": 3,
            "requiresUserInput": True,
        },
    }


def _advisor_type_from_mode(mode: ResearchMode) -> PlannerAdvisorType:
    if mode == "known_topic_or_brand":
        return "topic_advisor"
    return mode
