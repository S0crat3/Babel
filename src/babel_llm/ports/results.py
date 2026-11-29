from typing import Protocol

from babel_llm.domain.experiment import GenerationResult, Stage


class ResultStore(Protocol):
    def append(self, result: GenerationResult) -> None: ...

    def load(self, stage: Stage) -> list[GenerationResult]: ...
