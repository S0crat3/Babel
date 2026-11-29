from collections.abc import Sequence

from babel_llm.domain.corpus import ORIGINAL_LANGUAGE, Language
from babel_llm.domain.experiment import Stage, Trial
from babel_llm.domain.models import ModelSpec


def expand_trials(
    models: Sequence[ModelSpec],
    iterations: int,
    languages: Sequence[Language] | None = None,
) -> list[Trial]:
    """Expand the factorial design into trials, ordered by model, language, iteration.

    The original language is the translation target, so it is never a source.
    """
    if iterations < 1:
        raise ValueError(f"iterations must be >= 1, got {iterations}")
    selected = [
        lang
        for lang in (languages if languages is not None else Language)
        if lang is not ORIGINAL_LANGUAGE
    ]
    return [
        Trial(
            stage=Stage.BACK_TRANSLATION,
            model_key=model.key,
            language=language,
            iteration=iteration,
        )
        for model in models
        for language in selected
        for iteration in range(iterations)
    ]
