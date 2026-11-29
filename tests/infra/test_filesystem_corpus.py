from pathlib import Path

import pytest

from babel_llm.domain.corpus import Language
from babel_llm.domain.errors import MissingSourceError
from babel_llm.infra.filesystem_corpus import FilesystemCorpus


def test_reads_language_file_as_utf8_without_trailing_newlines(tmp_path: Path) -> None:
    (tmp_path / "ro.txt").write_text("  Mulțumesc.\n\n", encoding="utf-8")

    source = FilesystemCorpus(tmp_path).get(Language.RO)

    assert source.text == "  Mulțumesc."


def test_missing_file_raises_domain_error(tmp_path: Path) -> None:
    with pytest.raises(MissingSourceError):
        FilesystemCorpus(tmp_path).get(Language.FR)
