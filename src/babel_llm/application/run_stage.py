from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime

from babel_llm.application.prompts import PromptTemplates, build_messages
from babel_llm.domain.experiment import GenerationParams, GenerationResult, Trial
from babel_llm.domain.models import ModelSpec
from babel_llm.ports.corpus import CorpusRepository
from babel_llm.ports.generator import TextGenerator
from babel_llm.ports.results import ResultStore


@dataclass(frozen=True)
class RunReport:
    generated: int
    skipped: int


class StageRunner:
    """Runs trials, skipping those already stored (runs are resumable)."""

    def __init__(
        self,
        corpus: CorpusRepository,
        generator: TextGenerator,
        store: ResultStore,
        templates: PromptTemplates,
        clock: Callable[[], datetime],
        on_result: Callable[[GenerationResult], None] | None = None,
    ) -> None:
        self._corpus = corpus
        self._generator = generator
        self._store = store
        self._templates = templates
        self._clock = clock
        self._on_result = on_result

    def run(
        self,
        trials: Sequence[Trial],
        models: Mapping[str, ModelSpec],
        params: GenerationParams,
    ) -> RunReport:
        generated = skipped = 0
        stages = {t.stage for t in trials}
        done = {r.trial.trial_id for stage in stages for r in self._store.load(stage)}

        for trial in trials:
            if trial.trial_id in done:
                skipped += 1
                continue
            model = models[trial.model_key]
            # The source is always the author's text, so every model gets the same input.
            text = self._corpus.get(trial.language).text
            messages = build_messages(self._templates, trial.language, text)
            trial_params = params.for_iteration(trial.iteration)
            completion = self._generator.generate(model, messages, trial_params)
            result = GenerationResult(
                trial=trial,
                model=model,
                params=trial_params,
                messages=messages,
                completion=completion,
                backend=self._generator.backend,
                created_at=self._clock(),
            )
            self._store.append(result)
            generated += 1
            if self._on_result is not None:
                self._on_result(result)
        return RunReport(generated=generated, skipped=skipped)
