from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
BUILD_PERSONAS_PATH = REPO_ROOT / "scripts" / "build_personas.py"

spec = spec_from_file_location("build_personas", BUILD_PERSONAS_PATH)
assert spec is not None and spec.loader is not None
build_personas = module_from_spec(spec)
spec.loader.exec_module(build_personas)


def test_slugify_persona_name():
    assert build_personas.slugify("Steve Jobs") == "steve-jobs"


def test_examples_directory_exists():
    assert build_personas.EXAMPLES_DIR == REPO_ROOT / "examples"
    assert build_personas.EXAMPLES_DIR.exists()


def test_write_persona_stub_uses_explicit_output_dir(tmp_path: Path):
    output_path = build_personas.write_persona_stub("Steve Jobs", tmp_path)

    assert output_path == tmp_path / "steve-jobs.json"
    assert output_path.exists()
    assert output_path.read_text(encoding="utf-8") == (
        '{\n'
        '  "name": "Steve Jobs",\n'
        '  "slug": "steve-jobs",\n'
        '  "summary": "",\n'
        '  "mental_models": [],\n'
        '  "decision_heuristics": [],\n'
        '  "expression_dna": {},\n'
        '  "boundaries": []\n'
        "}"
    )


def test_write_persona_stub_uses_repo_root_output_dir_even_when_cwd_changes(
    monkeypatch,
):
    output_path = build_personas.PERSONAS_OUTPUT_DIR / "steve-jobs.json"

    if output_path.exists():
        output_path.unlink()

    monkeypatch.chdir(REPO_ROOT / "apps" / "api")
    written_path = build_personas.write_persona_stub("Steve Jobs")

    assert written_path == output_path
    assert written_path.exists()

    written_path.unlink()
