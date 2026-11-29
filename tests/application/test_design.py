import pytest

from babel_llm.application.design import expand_trials
from babel_llm.domain.corpus import Language
from tests.fakes import make_model


def test_covers_every_model_source_language_and_iteration() -> None:
    models = [make_model(f"m{i}") for i in range(6)]

    trials = expand_trials(models, iterations=5)

    assert len(trials) == 6 * 3 * 5
    assert len({t.trial_id for t in trials}) == len(trials)
    assert all(t.language is not Language.FR for t in trials)


def test_language_filter_restricts_trials() -> None:
    trials = expand_trials([make_model()], iterations=2, languages=[Language.RO])

    assert [t.trial_id for t in trials] == [
        "back-translation:qwen-official:ro:0",
        "back-translation:qwen-official:ro:1",
    ]


def test_rejects_non_positive_iterations() -> None:
    with pytest.raises(ValueError):
        expand_trials([make_model()], iterations=0)
