def retrieve_context(question: str) -> dict:
    return {
        "used_retrieval": True,
        "summary": f"Retrieved context for: {question}",
        "sources": [],
    }
