from pathlib import Path

import pytest

from babel_llm.cli import main
from babel_llm.domain.corpus import Language
from babel_llm.infra.jsonl_store import JsonlResultStore
from tests.fakes import make_result

CONFIG_DIR = Path(__file__).resolve().parents[1] / "config"


def test_plan_lists_the_90_trials_of_the_study(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["--config-dir", str(CONFIG_DIR), "plan"])

    out = capsys.readouterr().out.splitlines()
    assert code == 0
    assert out[0] == "back-translation:qwen-official:en:0"
    assert out[-1] == "90 trials"


def test_plan_with_filters(capsys: pytest.CaptureFixture[str]) -> None:
    main(
        [
            "--config-dir",
            str(CONFIG_DIR),
            "plan",
            "--model",
            "llama-uncensored",
            "--iterations",
            "2",
        ]
    )

    assert capsys.readouterr().out.splitlines()[-1] == "6 trials"


def test_plan_rejects_zero_iterations(capsys: pytest.CaptureFixture[str]) -> None:
    code = main(["--config-dir", str(CONFIG_DIR), "plan", "--iterations", "0"])

    assert code == 2
    assert "iterations" in capsys.readouterr().err


def test_duplicate_model_key_in_config_is_reported(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    entry = (CONFIG_DIR / "models.toml").read_text().split("[[models]]")[1]
    (tmp_path / "models.toml").write_text(("[[models]]" + entry) * 2)
    (tmp_path / "generation.toml").write_text((CONFIG_DIR / "generation.toml").read_text())

    code = main(["--config-dir", str(tmp_path), "plan"])

    assert code == 2
    assert "duplicate model key" in capsys.readouterr().err


def test_run_refuses_models_without_served_name(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    models = (
        (CONFIG_DIR / "models.toml")
        .read_text()
        .replace('served_model = "qwen2.5:7b-instruct-q8_0"', 'served_model = ""')
    )
    (tmp_path / "models.toml").write_text(models)
    (tmp_path / "generation.toml").write_text((CONFIG_DIR / "generation.toml").read_text())

    code = main(
        [
            "--config-dir",
            str(tmp_path),
            "--data-dir",
            str(tmp_path),
            "run",
            "--model",
            "qwen-official",
        ]
    )

    assert code == 2
    assert "served_model" in capsys.readouterr().err


def test_compare_writes_html_report(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    (tmp_path / "corpus").mkdir()
    (tmp_path / "corpus" / "fr.txt").write_text("bonjour le monde")
    JsonlResultStore(tmp_path / "runs").append(make_result(Language.ES, "salut le monde"))

    code = main(["--data-dir", str(tmp_path), "compare"])

    html = (tmp_path / "runs" / "report.html").read_text(encoding="utf-8")
    assert code == 0
    assert "1 trials" in capsys.readouterr().out
    assert 'class="del" data-span="0">bonjour</mark> ' in html
