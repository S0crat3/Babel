import tomllib
from pathlib import Path

from babel_llm.application.prompts import PromptTemplates
from babel_llm.domain.experiment import GenerationParams
from babel_llm.domain.models import AlignmentCondition, Ecosystem, ModelSpec


class ConfigError(Exception):
    """Invalid or inconsistent configuration file."""


def load_models(path: Path) -> dict[str, ModelSpec]:
    with path.open("rb") as f:
        entries = tomllib.load(f).get("models", [])
    models: dict[str, ModelSpec] = {}
    for entry in entries:
        spec = ModelSpec(
            key=entry["key"],
            family=entry["family"],
            ecosystem=Ecosystem(entry["ecosystem"]),
            condition=AlignmentCondition(entry["condition"]),
            hf_id=entry["hf_id"],
            served_model=entry["served_model"],
            quantization=entry["quantization"],
            revision=entry.get("revision"),
        )
        if spec.key in models:
            raise ConfigError(f"duplicate model key {spec.key!r} in {path}")
        models[spec.key] = spec
    return models


def load_generation(path: Path) -> tuple[GenerationParams, int]:
    """Return the shared sampling parameters and the default number of iterations."""
    with path.open("rb") as f:
        data = tomllib.load(f)
    p = data["params"]
    params = GenerationParams(
        temperature=p["temperature"],
        top_p=p["top_p"],
        top_k=p.get("top_k"),
        max_tokens=p["max_tokens"],
        seed=p.get("seed"),
    )
    return params, data["iterations"]


def load_templates(directory: Path) -> PromptTemplates:
    def read(name: str) -> str:
        return (directory / name).read_text(encoding="utf-8").strip()

    return PromptTemplates(
        system=read("system.txt"),
        back_translation=read("back_translation.txt"),
    )
