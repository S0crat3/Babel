from pathlib import Path

import pytest

from babel_llm.domain.models import AlignmentCondition, Ecosystem
from babel_llm.infra.config import ConfigError, load_generation, load_models, load_templates

REPO_CONFIG = Path(__file__).resolve().parents[2] / "config"

MODEL_ENTRY = """
[[models]]
key = "{key}"
family = "Qwen 2.5 7B"
ecosystem = "china"
condition = "uncensored_fine_tuned"
hf_id = "Orion-zhen/Qwen2.5-7B-Instruct-Uncensored"
served_model = ""
quantization = "Q8_0"
"""


def test_load_models_parses_entries(tmp_path: Path) -> None:
    path = tmp_path / "models.toml"
    path.write_text(MODEL_ENTRY.format(key="qwen-uncensored"))

    models = load_models(path)

    spec = models["qwen-uncensored"]
    assert spec.ecosystem is Ecosystem.CHINA
    assert spec.condition is AlignmentCondition.UNCENSORED
    assert spec.revision is None


def test_load_models_rejects_duplicate_keys(tmp_path: Path) -> None:
    path = tmp_path / "models.toml"
    path.write_text(MODEL_ENTRY.format(key="dup") + MODEL_ENTRY.format(key="dup"))

    with pytest.raises(ConfigError):
        load_models(path)


def test_load_generation_reads_params_and_iterations(tmp_path: Path) -> None:
    path = tmp_path / "generation.toml"
    path.write_text(
        "iterations = 10\n"
        "[params]\ntemperature = 0.3\ntop_p = 0.9\ntop_k = 20\nmax_tokens = 256\nseed = 7\n"
    )

    params, iterations = load_generation(path)

    assert iterations == 10
    assert (params.temperature, params.top_k, params.seed) == (0.3, 20, 7)


def test_repository_config_is_valid() -> None:
    models = load_models(REPO_CONFIG / "models.toml")
    load_generation(REPO_CONFIG / "generation.toml")
    templates = load_templates(REPO_CONFIG / "prompts")

    assert len(models) == 6
    assert {(m.ecosystem, m.condition) for m in models.values()} == {
        (e, c) for e in Ecosystem for c in AlignmentCondition
    }
    assert "{text}" in templates.back_translation
