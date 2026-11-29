from collections.abc import Sequence
from typing import Protocol

from babel_llm.domain.experiment import Completion, GenerationParams, Message
from babel_llm.domain.models import ModelSpec


class TextGenerator(Protocol):
    @property
    def backend(self) -> str:
        """Identifies where generations come from (e.g. the endpoint URL)."""
        ...

    def generate(
        self, model: ModelSpec, messages: Sequence[Message], params: GenerationParams
    ) -> Completion: ...
