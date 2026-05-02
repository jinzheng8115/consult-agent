from __future__ import annotations

from .schemas import AdvisorBuildValidation


def extract_frontmatter(markdown: str) -> tuple[dict[str, str], list[str]]:
    errors: list[str] = []
    if not markdown.startswith("---\n"):
        return {}, ["缺少 YAML frontmatter。"]

    closing_index = markdown.find("\n---", 4)
    if closing_index < 0:
        return {}, ["YAML frontmatter 缺少结束分隔符。"]

    raw_frontmatter = markdown[4:closing_index].strip("\n")
    fields: dict[str, str] = {}
    current_key: str | None = None
    for line in raw_frontmatter.splitlines():
        if not line.strip():
            continue
        if line.startswith((" ", "\t")) and current_key:
            fields[current_key] = f"{fields[current_key]}\n{line.strip()}".strip()
            continue
        if ":" not in line:
            errors.append(f"YAML frontmatter 存在无法解析的行：{line}")
            continue
        key, value = line.split(":", 1)
        current_key = key.strip()
        fields[current_key] = value.strip().strip('"').strip("'")

    return fields, errors


def validate_skill(
    markdown: str,
    profile: dict[str, object],
    *,
    slug: str,
) -> AdvisorBuildValidation:
    errors: list[str] = []
    frontmatter, frontmatter_errors = extract_frontmatter(markdown)
    errors.extend(frontmatter_errors)
    expected_name = f"{slug}-perspective"
    if frontmatter.get("name") != expected_name:
        errors.append(f"frontmatter name 必须是 {expected_name}。")
    if not frontmatter.get("description"):
        errors.append("缺少 description。")
    if "# " not in markdown:
        errors.append("缺少一级标题。")
    if "诚实边界" not in markdown:
        errors.append("缺少诚实边界。")
    if "不代表本人" not in markdown:
        errors.append("缺少不代表本人的边界说明。")
    if not str(profile.get("routerSummary", "")).strip():
        errors.append("profile.json 缺少 routerSummary。")
    if not isinstance(profile.get("expertise"), list) or not profile.get("expertise"):
        errors.append("profile.json 缺少 expertise。")
    if not isinstance(profile.get("exampleQuestions"), list) or not profile.get(
        "exampleQuestions"
    ):
        errors.append("profile.json 缺少 exampleQuestions。")
    return AdvisorBuildValidation(ok=not errors, errors=errors)
