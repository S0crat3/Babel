# Babel

Code and data for the paper:

> Corina Chutaux. *Cross-Language Convergence and the Emergence of an "AI Tone" in LLM-Generated
> Translation.* 47th Translating and the Computer Conference (TC47).
> STIH (Sens, Texte, Informatique, Histoire), Sorbonne University.

The study asks whether language models keep the voice of a text when they translate it. One
author wrote a text in French and translated it into English, Spanish and Romanian. Six
open-weight models then translate those three versions back into French, and each output is
compared with the French original.

- **6 models**: Qwen 2.5 7B, Mistral 7B v0.3 and Llama 3.1 8B, each as the official
  instruction-tuned checkpoint and as an uncensored fine-tune
- **3 source languages**: English, Spanish, Romanian, all translated into French
- **5 runs** per model and language: **90 outputs**

The protocol is detailed in [`docs/experiment_design.md`](docs/experiment_design.md).

## What is published here

| Path | Content |
|---|---|
| `data/corpus/` | the French original and the author's three translations |
| `data/runs/back-translation.jsonl` | the 90 model outputs, each with its prompts, sampling parameters and model provenance |
| `data/runs/report.html` | the comparison report built from those outputs: side-by-side diffs and the figures of Table 2 |
| `config/` | the 6 checkpoints, the sampling parameters and the prompts used |

GitHub shows HTML files as source, so download [`report.html`](data/runs/report.html) and open it
in a browser. `uv run babel compare` rebuilds it from these files. The manual
ratings of the paper (Tables 3 and 4) were assigned by the author and are not produced by this code.

In trial ids and file names the task is called `back-translation`, because the sources are the
author's own translations of the French original.

## Setup

Requirements: [uv](https://docs.astral.sh/uv/). Generating new outputs also needs an
OpenAI-compatible server such as [Ollama](https://ollama.com) or LM Studio.

```sh
uv sync                  # creates .venv with Python 3.12 and dev tools
cp .env.example .env     # set BABEL_BASE_URL (and BABEL_API_KEY for hosted APIs)
```

To run the models yourself, pull each `served_model` of `config/models.toml` on your server, e.g.
`ollama pull qwen2.5:7b-instruct-q8_0`.

## Usage

```sh
# List the trials (90 with the published configuration)
uv run babel plan
uv run babel plan --model qwen-official --language ro

# Translate; trials already stored in data/runs/ are skipped
uv run --env-file .env babel run --model qwen-official

# Write data/runs/report.html (or --out PATH)
uv run babel compare
```

`--model KEY` and `--language CODE` are repeatable filters; `--iterations N` overrides
`config/generation.toml`. Since the 90 published outputs are stored, `babel run` generates nothing
unless you remove them, add a model or raise the number of iterations.

### The comparison report

`report.html` opens in any browser, without a server. It has two tabs.

**Side by side** shows one output next to the French original, paragraph by paragraph, with the
changed passages highlighted on both sides (hover one to light up its counterpart). A word
rewritten as several words reads as one change. **Print all** prints every trial in A4 landscape.

**Metrics** has two sortable tables: one row per model and language (Table 2 of the paper) and
one row per output. The columns are computed as follows.

- **% changed**: both texts are split into words and punctuation marks, and
  `1 - difflib.SequenceMatcher.ratio()` is taken over the two token lists. It is the share of
  tokens, counted over both texts, that have no counterpart in the other. This is a similarity
  ratio, not a Levenshtein distance, which would give higher values.
- **Length**: output words relative to reference words (+5% means 5% longer).
- **Std dev**: population standard deviation of % changed over the runs.
- **Edits**: number of separate changed passages.

These figures measure surface difference only. A high value is not a loss of meaning, and a low
one does not mean that the voice of the text was kept.

## Project layout

```
config/              models, sampling parameters, prompt templates
data/corpus/         source texts
data/runs/           model outputs (JSONL) and the generated report
docs/                experiment design
src/babel_llm/
  domain/            languages, models, trials
  ports/             interfaces: text generator, corpus, result store
  application/       trial design, prompts, runner, comparison
  infra/             TOML config, filesystem corpus, JSONL store, HTTP client, HTML report
  cli.py             command line and composition root
tests/               mirrors src/, with in-memory fakes in tests/fakes.py
```

Dependencies point inwards: `domain` imports nothing from the project, `application` depends
only on `domain` and `ports`, and `infra` and `cli.py` wire everything together.

## Development

```sh
uv run pytest
uv run ruff check . && uv run ruff format --check .
uv run mypy
```

## Citation

```bibtex
@inproceedings{chutaux-babel,
  author    = {Chutaux, Corina},
  title     = {Cross-Language Convergence and the Emergence of an ``AI Tone'' in LLM-Generated Translation},
  booktitle = {Proceedings of the 47th Translating and the Computer Conference (TC47)}
}
```

## Licence

The code is under the [MIT licence](LICENSE). The corpus and the model outputs in `data/` are
under [CC BY-NC-ND 4.0](data/LICENSE): they may be shared with attribution, but not modified or
used commercially.
