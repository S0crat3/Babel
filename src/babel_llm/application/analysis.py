"""Pairs each stored output with the text it is compared against."""

from collections.abc import Sequence
from dataclasses import dataclass

from babel_llm.domain.corpus import ORIGINAL_LANGUAGE
from babel_llm.domain.experiment import GenerationResult
from babel_llm.ports.corpus import CorpusRepository


@dataclass(frozen=True)
class ComparisonPair:
    trial_id: str
    reference: str
    output: str


def comparison_pairs(
    corpus: CorpusRepository, results: Sequence[GenerationResult]
) -> list[ComparisonPair]:
    """Every translation is compared to the French original written by the author."""
    if not results:
        return []
    reference = corpus.get(ORIGINAL_LANGUAGE).text
    return [ComparisonPair(r.trial.trial_id, reference, r.completion.text) for r in results]
