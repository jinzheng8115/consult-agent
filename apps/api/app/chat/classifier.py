from typing import Literal

ChatClassification = Literal["framework", "fact", "mixed"]

FRAMEWORK_MARKERS = ("怎么解释", "如何解释", "怎么看", "如何看待")
RECENT_MARKERS = ("现在", "最近", "today", "latest", "目前")
FACT_MARKERS = ("谁", "何时", "什么时候", "哪年", "is who", "who is")


def classify_question(question: str) -> ChatClassification:
    if any(marker in question for marker in RECENT_MARKERS):
        return "mixed"
    if any(marker in question for marker in FACT_MARKERS):
        return "fact"
    if any(marker in question for marker in FRAMEWORK_MARKERS):
        return "framework"
    return "framework"
