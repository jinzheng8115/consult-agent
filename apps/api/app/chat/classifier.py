def classify_question(question: str) -> str:
    recent_markers = ["现在", "最近", "today", "latest", "目前"]
    if any(marker in question for marker in recent_markers):
        return "mixed"
    return "framework"
