from app.chat.classifier import classify_question


def test_classify_framework_question():
    assert classify_question("费曼会怎么解释量子计算？") == "framework"


def test_classify_fact_question():
    assert classify_question("OpenAI 的 CEO 是谁？") == "fact"


def test_classify_recent_fact_question():
    assert classify_question("OpenAI 和 Anthropic 现在谁方向更对？") == "mixed"
