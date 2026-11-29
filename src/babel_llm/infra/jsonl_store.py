import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any

from babel_llm.domain.corpus import Language
from babel_llm.domain.experiment import (
    Completion,
    GenerationParams,
    GenerationResult,
    Message,
    Stage,
    Trial,
)
from babel_llm.domain.models import AlignmentCondition, Ecosystem, ModelSpec


class JsonlResultStore:
    """Appends one JSON object per line to ``<directory>/<stage>.jsonl``."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def append(self, result: GenerationResult) -> None:
        self._directory.mkdir(parents=True, exist_ok=True)
        line = json.dumps(_to_record(result), ensure_ascii=False)
        with self._path(result.trial.stage).open("a", encoding="utf-8") as f:
            f.write(line + "\n")

    def load(self, stage: Stage) -> list[GenerationResult]:
        path = self._path(stage)
        if not path.exists():
            return []
        with path.open(encoding="utf-8") as f:
            return [_from_record(json.loads(line)) for line in f if line.strip()]

    def _path(self, stage: Stage) -> Path:
        return self._directory / f"{stage}.jsonl"


def _to_record(result: GenerationResult) -> dict[str, Any]:
    trial = result.trial
    return {
        "trial_id": trial.trial_id,
        "stage": trial.stage,
        "model_key": trial.model_key,
        "language": trial.language,
        "iteration": trial.iteration,
        "model": asdict(result.model),
        "params": asdict(result.params),
        "messages": [asdict(m) for m in result.messages],
        "output": result.completion.text,
        "returned_model": result.completion.returned_model,
        "finish_reason": result.completion.finish_reason,
        "usage": result.completion.usage,
        "backend": result.backend,
        "created_at": result.created_at.isoformat(),
    }


def _from_record(record: dict[str, Any]) -> GenerationResult:
    model = record["model"]
    return GenerationResult(
        trial=Trial(
            stage=Stage(record["stage"]),
            model_key=record["model_key"],
            language=Language(record["language"]),
            iteration=record["iteration"],
        ),
        model=ModelSpec(
            **{
                **model,
                "ecosystem": Ecosystem(model["ecosystem"]),
                "condition": AlignmentCondition(model["condition"]),
            }
        ),
        params=GenerationParams(**record["params"]),
        messages=tuple(Message(**m) for m in record["messages"]),
        completion=Completion(
            text=record["output"],
            returned_model=record["returned_model"],
            finish_reason=record["finish_reason"],
            usage=record["usage"],
        ),
        backend=record["backend"],
        created_at=datetime.fromisoformat(record["created_at"]),
    )
