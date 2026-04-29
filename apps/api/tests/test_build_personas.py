import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))

from scripts.build_personas import slugify


def test_slugify_persona_name():
    assert slugify("Steve Jobs") == "steve-jobs"


def test_examples_directory_exists():
    assert Path("examples").exists()
