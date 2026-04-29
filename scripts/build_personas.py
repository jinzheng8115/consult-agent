from __future__ import annotations

import json
import re
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLES_DIR = REPO_ROOT / "examples"
PERSONAS_OUTPUT_DIR = REPO_ROOT / "packages" / "personas" / "output"


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def build_persona_stub_payload(name: str) -> dict[str, object]:
    slug = slugify(name)
    return {
        "name": name,
        "slug": slug,
        "summary": "",
        "mental_models": [],
        "decision_heuristics": [],
        "expression_dna": {},
        "boundaries": [],
    }


def write_persona_stub(name: str, output_dir: Path | None = None) -> Path:
    output_dir = output_dir or PERSONAS_OUTPUT_DIR
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / f"{slugify(name)}.json"
    output_path.write_text(
        json.dumps(build_persona_stub_payload(name), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return output_path


def main() -> int:
    PERSONAS_OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
