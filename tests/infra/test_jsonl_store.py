from pathlib import Path

from babel_llm.domain.corpus import Language
from babel_llm.domain.experiment import Completion, GenerationResult, Message, Stage, Trial
from babel_llm.infra.jsonl_store import JsonlResultStore
from tests.fakes import FIXED_NOW, make_model, make_params


def _result(iteration: int) -> GenerationResult:
    return GenerationResult(
        trial=Trial(Stage.BACK_TRANSLATION, "qwen-official", Language.RO, iteration),
        model=make_model(),
        params=make_params(),
        messages=(Message("system", "S"), Message("user", "Traduce: țară")),
        completion=Completion("pays", "qwen2.5:7b-instruct-q8_0", "stop", {"total_tokens": 9}),
        backend="http://localhost:11434/v1",
        created_at=FIXED_NOW,
    )


def test_round_trip_preserves_results(tmp_path: Path) -> None:
    store = JsonlResultStore(tmp_path / "runs")
    results = [_result(0), _result(1)]

    for result in results:
        store.append(result)

    assert store.load(Stage.BACK_TRANSLATION) == results
    assert (tmp_path / "runs" / "back-translation.jsonl").exists()


def test_load_without_file_returns_empty(tmp_path: Path) -> None:
    assert JsonlResultStore(tmp_path).load(Stage.BACK_TRANSLATION) == []


def test_non_ascii_text_is_written_readably(tmp_path: Path) -> None:
    store = JsonlResultStore(tmp_path)
    store.append(_result(0))

    assert "țară" in (tmp_path / "back-translation.jsonl").read_text(encoding="utf-8")
