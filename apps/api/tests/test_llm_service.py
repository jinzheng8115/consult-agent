from app.llm.service import build_chat_messages


def test_build_chat_messages_includes_persona_and_user_question():
    messages = build_chat_messages(
        persona_name="Steve Jobs",
        persona_summary="Sharp product judgment.",
        question="How should I simplify this product?",
        retrieval_summary=None,
    )

    assert messages[0]["role"] == "system"
    assert "Steve Jobs" in messages[0]["content"]
    assert messages[-1] == {
        "role": "user",
        "content": "How should I simplify this product?",
    }
