"""In-memory test doubles for the ports."""

from collections.abc import Sequence
from datetime import UTC, datetime

from babel_llm.domain.corpus import Language, SourceText
from babel_llm.domain.errors import MissingSourceError
from babel_llm.domain.experiment import (
    Completion,
    GenerationParams,
    GenerationResult,
    Message,
    Stage,
    Trial,
)
from babel_llm.domain.models import AlignmentCondition, Ecosystem, ModelSpec

FIXED_NOW = datetime(2026, 1, 1, tzinfo=UTC)


def make_model(key: str = "qwen-official") -> ModelSpec:
    return ModelSpec(
        key=key,
        family="Qwen 2.5 7B",
        ecosystem=Ecosystem.CHINA,
        condition=AlignmentCondition.OFFICIAL,
        hf_id="Qwen/Qwen2.5-7B-Instruct",
        served_model="qwen2.5:7b-instruct-q8_0",
        quantization="Q8_0",
    )


def make_params() -> GenerationParams:
    return GenerationParams(temperature=0.7, top_p=0.95, top_k=40, max_tokens=512, seed=42)


def make_result(
    language: Language,
    output: str,
    iteration: int = 0,
    model: ModelSpec | None = None,
) -> GenerationResult:
    model = model or make_model()
    return GenerationResult(
        trial=Trial(Stage.BACK_TRANSLATION, model.key, language, iteration),
        model=model,
        params=make_params(),
        messages=(Message("user", "U"),),
        completion=Completion(output, model.served_model, "stop"),
        backend="fake://generator",
        created_at=FIXED_NOW,
    )


class FakeGenerator:
    """Echoes the last user message, prefixed with the model key."""

    backend = "fake://generator"

    def __init__(self) -> None:
        self.calls: list[tuple[ModelSpec, tuple[Message, ...], GenerationParams]] = []

    def generate(
        self, model: ModelSpec, messages: Sequence[Message], params: GenerationParams
    ) -> Completion:
        self.calls.append((model, tuple(messages), params))
        return Completion(
            text=f"[{model.key}] {messages[-1].content}",
            returned_model=model.served_model,
            finish_reason="stop",
            usage={"completion_tokens": 1},
        )


class InMemoryCorpus:
    def __init__(self, texts: dict[Language, str]) -> None:
        self._texts = texts

    def get(self, language: Language) -> SourceText:
        if language not in self._texts:
            raise MissingSourceError(f"no source text for {language}")
        return SourceText(language=language, text=self._texts[language])


class InMemoryResultStore:
    def __init__(self) -> None:
        self.results: list[GenerationResult] = []

    def append(self, result: GenerationResult) -> None:
        self.results.append(result)

    def load(self, stage: Stage) -> list[GenerationResult]:
        return [r for r in self.results if r.trial.stage is stage]
