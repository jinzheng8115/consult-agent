from __future__ import annotations

import json
import re
from pathlib import Path


def slugify(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def write_persona_stub(name: str) -> Path:
    output_dir = Path("packages/personas/output")
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / f"{slugify(name)}.json"
    output_path.write_text(
        json.dumps(
            {
                "name": name,
                "slug": slugify(name),
                "summary": "",
                "mental_models": [],
                "decision_heuristics": [],
                "expression_dna": {},
                "boundaries": [],
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return output_path


def main() -> int:
    output_dir = Path("packages/personas/output")
    output_dir.mkdir(parents=True, exist_ok=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
