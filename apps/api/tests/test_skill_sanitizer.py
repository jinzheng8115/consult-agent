from app.advisor_builds.skill_sanitizer import sanitize_skill_markdown


def test_sanitize_skill_markdown_removes_noisy_openers_only_in_opening_section():
    markdown = """# 某顾问

## 可以这样开场
- 关键词：产品、战略、增长
- ProcessOn 产品战略图
- 年度总结模板
- RSS 订阅清单
- Podcast episode list
- 加载中
- 相关内容
- 如果按这个顾问的视角看，我现在最该先判断什么？
- 我在做一个新产品，如果按这个顾问的视角看，我现在最该先判断什么？

## 适合咨询
- 关键词：这里是能力标签，不该被删
- RSS 信息流整理与输入习惯
"""

    sanitized = sanitize_skill_markdown(markdown)

    assert "## 可以这样开场\n- 如果按这个顾问的视角看，我现在最该先判断什么？" in sanitized
    assert "关键词：产品、战略、增长" not in sanitized
    assert "ProcessOn 产品战略图" not in sanitized
    assert "年度总结模板" not in sanitized
    assert "RSS 订阅清单" not in sanitized
    assert "Podcast episode list" not in sanitized
    assert "\n- 加载中\n" not in sanitized
    assert "\n- 相关内容\n" not in sanitized
    assert "- 关键词：这里是能力标签，不该被删" in sanitized
    assert "- RSS 信息流整理与输入习惯" in sanitized


def test_sanitize_skill_markdown_removes_template_like_openers():
    markdown = """# 某顾问

## 可以这样开场
- 张一鸣｜产品复盘模板｜年度总结模板
- ProcessOn
- 请用这个顾问的视角，帮我判断这个产品现在该不该继续做。
"""

    sanitized = sanitize_skill_markdown(markdown)

    assert "张一鸣｜产品复盘模板｜年度总结模板" not in sanitized
    assert "ProcessOn" not in sanitized
    assert "请用这个顾问的视角，帮我判断这个产品现在该不该继续做。" in sanitized


def test_sanitize_skill_markdown_removes_multi_speaker_noisy_openers():
    markdown = """# 某顾问

## 可以这样开场
- 张三认为你应该先做用户访谈
- 李四助手建议你先别扩品类
- 某模板建议先做年度复盘
- 如果你只能先做一件事，这一步最该做什么？
"""

    sanitized = sanitize_skill_markdown(markdown)

    assert "张三认为你应该先做用户访谈" not in sanitized
    assert "李四助手建议你先别扩品类" not in sanitized
    assert "某模板建议先做年度复盘" not in sanitized
    assert "如果你只能先做一件事，这一步最该做什么？" in sanitized


def test_sanitize_skill_markdown_keeps_normal_questions_with_advice_words():
    markdown = """# 某顾问

## 可以这样开场
- 你建议我先做什么？
- 有什么建议可以帮我开始吗？
- 王五助手建议先换个方向
"""

    sanitized = sanitize_skill_markdown(markdown)

    assert "- 你建议我先做什么？" in sanitized
    assert "- 有什么建议可以帮我开始吗？" in sanitized
    assert "王五助手建议先换个方向" not in sanitized


def test_sanitize_skill_markdown_removes_long_excerpt_like_openers():
    markdown = """# 某顾问

## 可以这样开场
- 他在一次长访谈里详细谈到，组织在跨周期扩张时往往会因为信息链路、例会机制、责任划分和预算约束同时失真而出现反复拉扯，因此团队应该先统一节奏再扩张。
- 我现在资源有限，应该先保增长还是先保产品体验？
"""

    sanitized = sanitize_skill_markdown(markdown)

    assert "他在一次长访谈里详细谈到" not in sanitized
    assert "我现在资源有限，应该先保增长还是先保产品体验？" in sanitized


def test_sanitize_skill_markdown_dedupes_highly_similar_openers():
    markdown = """# 某顾问

## 可以这样开场
- 如果按乔布斯的产品思维来看，我下一步该怎么做？
- 按乔布斯的产品思维来看，我下一步该怎么做？
- 请从乔布斯的产品思维出发，告诉我下一步该怎么做。
- 我这个版本该继续打磨还是尽快上线？
"""

    sanitized = sanitize_skill_markdown(markdown)

    assert sanitized.count("乔布斯的产品思维") == 1
    assert "我这个版本该继续打磨还是尽快上线？" in sanitized


def test_sanitize_skill_markdown_keeps_semantically_distinct_questions():
    markdown = """# 某顾问

## 可以这样开场
- 如果按乔布斯的产品思维来看，我下一步该怎么做？
- 如果按乔布斯的产品思维来看，我这周最不该做什么？
"""

    sanitized = sanitize_skill_markdown(markdown)

    assert "- 如果按乔布斯的产品思维来看，我下一步该怎么做？" in sanitized
    assert "- 如果按乔布斯的产品思维来看，我这周最不该做什么？" in sanitized


def test_sanitize_skill_markdown_keeps_non_bullet_lines_unchanged():
    markdown = """# 某顾问

## 可以这样开场
以下问题更适合拿来直接发问：
- ProcessOn
- 我该先验证需求还是先补方案？

## 适合咨询
- 战略取舍
"""

    sanitized = sanitize_skill_markdown(markdown)

    assert "以下问题更适合拿来直接发问：" in sanitized
    assert "- 我该先验证需求还是先补方案？" in sanitized
    assert "- ProcessOn" not in sanitized


def test_sanitize_skill_markdown_preserves_trailing_newline():
    markdown = """# 某顾问

## 可以这样开场
- ProcessOn
- 我该先验证需求还是先补方案？
"""

    sanitized = sanitize_skill_markdown(markdown)

    assert sanitized.endswith("\n")
