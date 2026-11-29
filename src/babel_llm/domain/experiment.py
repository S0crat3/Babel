from dataclasses import dataclass, field, replace
from datetime import datetime
from enum import StrEnum
from typing import Any

from babel_llm.domain.corpus import Language
from babel_llm.domain.models import ModelSpec


class Stage(StrEnum):
    # The study has a single stage; trial ids and stored records carry its name.
    BACK_TRANSLATION = "back-translation"


@dataclass(frozen=True)
class GenerationParams:
    temperature: float
    top_p: float
    top_k: int | None
    max_tokens: int
    seed: int | None
    """Base seed; each iteration uses ``seed + iteration`` (see ``for_iteration``)."""

    def for_iteration(self, iteration: int) -> "GenerationParams":
        if self.seed is None:
            return self
        return replace(self, seed=self.seed + iteration)


@dataclass(frozen=True)
class Trial:
    stage: Stage
    model_key: str
    language: Language
    iteration: int

    # Parsed back by splitting on ":", so model keys must not contain one.
    @property
    def trial_id(self) -> str:
        return f"{self.stage}:{self.model_key}:{self.language}:{self.iteration}"


@dataclass(frozen=True)
class Message:
    role: str
    content: str


@dataclass(frozen=True)
class Completion:
    text: str
    returned_model: str | None
    finish_reason: str | None
    usage: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class GenerationResult:
    """A model output with everything needed to reproduce and audit it."""

    trial: Trial
    model: ModelSpec
    params: GenerationParams
    messages: tuple[Message, ...]
    completion: Completion
    backend: str
    created_at: datetime
