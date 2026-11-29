from babel_llm.application.design import expand_trials
from babel_llm.application.prompts import PromptTemplates
from babel_llm.application.run_stage import StageRunner
from babel_llm.domain.corpus import Language
from tests.fakes import (
    FIXED_NOW,
    FakeGenerator,
    InMemoryCorpus,
    InMemoryResultStore,
    make_model,
    make_params,
)

TEMPLATES = PromptTemplates(
    system="SYSTEM", back_translation="{source_language}->{target_language}: {text}"
)
CORPUS = {
    Language.FR: "texte",
    Language.EN: "text",
    Language.ES: "texto",
    Language.RO: "textul",
}


def _runner(generator: FakeGenerator, store: InMemoryResultStore) -> StageRunner:
    return StageRunner(
        corpus=InMemoryCorpus(CORPUS),
        generator=generator,
        store=store,
        templates=TEMPLATES,
        clock=lambda: FIXED_NOW,
    )


def test_generates_and_stores_with_provenance() -> None:
    generator, store = FakeGenerator(), InMemoryResultStore()
    model = make_model()
    trials = expand_trials([model], iterations=2)

    report = _runner(generator, store).run(trials, {model.key: model}, make_params())

    assert (report.generated, report.skipped) == (6, 0)
    first = store.results[0]
    assert first.trial.trial_id == "back-translation:qwen-official:en:0"
    assert first.completion.text == "[qwen-official] English->French: text"
    assert first.params.seed == 42
    assert store.results[1].params.seed == 43
    assert first.backend == "fake://generator"
    assert first.created_at == FIXED_NOW


def test_rerun_skips_completed_trials() -> None:
    generator, store = FakeGenerator(), InMemoryResultStore()
    model = make_model()
    trials = expand_trials([model], iterations=1)
    runner = _runner(generator, store)
    runner.run(trials, {model.key: model}, make_params())

    report = runner.run(trials, {model.key: model}, make_params())

    assert (report.generated, report.skipped) == (0, 3)
    assert len(generator.calls) == 3
