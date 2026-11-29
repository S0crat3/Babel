"""Command-line entry point and composition root."""

import argparse
import os
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from babel_llm.application.analysis import comparison_pairs
from babel_llm.application.compare import diff_pair
from babel_llm.application.design import expand_trials
from babel_llm.application.run_stage import StageRunner
from babel_llm.domain.corpus import ORIGINAL_LANGUAGE, Language
from babel_llm.domain.errors import DomainError
from babel_llm.domain.experiment import GenerationResult, Stage
from babel_llm.infra.config import ConfigError, load_generation, load_models, load_templates
from babel_llm.infra.filesystem_corpus import FilesystemCorpus
from babel_llm.infra.html_report import write_report
from babel_llm.infra.jsonl_store import JsonlResultStore
from babel_llm.infra.openai_compatible import OpenAICompatibleGenerator

DEFAULT_BASE_URL = "http://localhost:11434/v1"


def main(argv: Sequence[str] | None = None) -> int:
    # Exit codes: 2 for bad usage or configuration, 1 for a run that failed.
    args = _parser().parse_args(argv)
    if args.command == "compare":
        return _compare(args)
    try:
        models = load_models(args.config_dir / "models.toml")
        params, default_iterations = load_generation(args.config_dir / "generation.toml")
    except ConfigError as error:
        print(error, file=sys.stderr)
        return 2

    unknown = set(args.models or []) - models.keys()
    if unknown:
        print(f"unknown model key(s): {', '.join(sorted(unknown))}", file=sys.stderr)
        return 2
    iterations = default_iterations if args.iterations is None else args.iterations
    if iterations < 1:
        print(f"iterations must be >= 1, got {iterations}", file=sys.stderr)
        return 2
    selected = [models[k] for k in args.models] if args.models else list(models.values())
    languages = [Language(code) for code in args.languages] if args.languages else None
    trials = expand_trials(selected, iterations, languages)

    if args.command == "plan":
        for trial in trials:
            print(trial.trial_id)
        print(f"{len(trials)} trials")
        return 0

    not_served = [m.key for m in selected if not m.served_model]
    if not_served:
        print(f"set served_model in models.toml for: {', '.join(not_served)}", file=sys.stderr)
        return 2

    generator = OpenAICompatibleGenerator(
        os.environ.get("BABEL_BASE_URL", DEFAULT_BASE_URL),
        api_key=os.environ.get("BABEL_API_KEY") or None,
    )
    runner = StageRunner(
        corpus=FilesystemCorpus(args.data_dir / "corpus"),
        generator=generator,
        store=JsonlResultStore(args.data_dir / "runs"),
        templates=load_templates(args.config_dir / "prompts"),
        clock=lambda: datetime.now(UTC),
        on_result=_print_progress,
    )
    try:
        report = runner.run(trials, models, params)
    except DomainError as error:
        print(error, file=sys.stderr)
        return 1
    finally:
        generator.close()
    print(f"generated {report.generated}, skipped {report.skipped} (already stored)")
    return 0


def _print_progress(result: GenerationResult) -> None:
    print(f"{result.trial.trial_id} ({result.completion.finish_reason})", flush=True)


def _compare(args: argparse.Namespace) -> int:
    results = JsonlResultStore(args.data_dir / "runs").load(Stage.BACK_TRANSLATION)
    pairs = comparison_pairs(FilesystemCorpus(args.data_dir / "corpus"), results)
    out = args.out or args.data_dir / "runs" / "report.html"
    write_report(out, [diff_pair(p) for p in pairs])
    print(f"wrote {out} ({len(pairs)} trials)")
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="babel", description=__doc__)
    parser.add_argument("--config-dir", type=Path, default=Path("config"))
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [
        ("plan", "list the trials a run would execute"),
        ("run", "translate and store outputs for the selected trials (resumable)"),
    ]:
        command = commands.add_parser(name, help=help_text)
        command.add_argument(
            "--model", dest="models", action="append", help="model key (repeatable; default: all)"
        )
        command.add_argument(
            "--language",
            dest="languages",
            action="append",
            choices=[lang.value for lang in Language if lang is not ORIGINAL_LANGUAGE],
            help="source language (repeatable; default: all)",
        )
        command.add_argument("--iterations", type=int, help="default: from generation.toml")

    compare = commands.add_parser(
        "compare", help="write an HTML page diffing each stored output against the original"
    )
    compare.add_argument("--out", type=Path, help="default: <data-dir>/runs/report.html")
    return parser
