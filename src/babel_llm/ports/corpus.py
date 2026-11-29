from typing import Protocol

from babel_llm.domain.corpus import Language, SourceText


class CorpusRepository(Protocol):
    def get(self, language: Language) -> SourceText:
        """Return the source text, or raise ``MissingSourceError``."""
        ...
