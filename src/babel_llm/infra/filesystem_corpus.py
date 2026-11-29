from pathlib import Path

from babel_llm.domain.corpus import Language, SourceText
from babel_llm.domain.errors import MissingSourceError


class FilesystemCorpus:
    """Reads ``<directory>/<language code>.txt`` (e.g. ``fr.txt``) as UTF-8."""

    def __init__(self, directory: Path) -> None:
        self._directory = directory

    def get(self, language: Language) -> SourceText:
        path = self._directory / f"{language}.txt"
        if not path.is_file():
            raise MissingSourceError(f"missing corpus file {path}")
        return SourceText(language=language, text=path.read_text(encoding="utf-8").rstrip("\n"))
