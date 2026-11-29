from babel_llm.domain.corpus import Language
from babel_llm.domain.experiment import GenerationParams, Stage, Trial


def test_trial_id_is_deterministic_and_readable() -> None:
    trial = Trial(
        stage=Stage.BACK_TRANSLATION, model_key="qwen-official", language=Language.RO, iteration=3
    )

    assert trial.trial_id == "back-translation:qwen-official:ro:3"


def test_params_for_iteration_offsets_seed() -> None:
    params = GenerationParams(temperature=0.7, top_p=0.95, top_k=40, max_tokens=512, seed=42)

    assert params.for_iteration(0).seed == 42
    assert params.for_iteration(4).seed == 46
    assert params.for_iteration(4).temperature == 0.7


def test_params_for_iteration_keeps_seed_unset() -> None:
    params = GenerationParams(temperature=0.7, top_p=0.95, top_k=None, max_tokens=512, seed=None)

    assert params.for_iteration(2).seed is None
