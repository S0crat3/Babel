# Experiment design

This document describes the protocol behind the outputs in `data/runs/`. The paper gives the
motivation, the related work and the results.

## Research question

To what extent do language models preserve the linguistic, stylistic and cultural specificity of a
text when they translate it, in particular its ambiguities and its authorial voice? And do their
translations show recurrent levelling-out that may add up to a standardized style?

The comparison runs across source languages, model families, post-training conditions and
repeated generations, to tell isolated translation choices from systematic tendencies.

## Factors

| Factor | Levels |
|---|---|
| Development ecosystem | China (Qwen 2.5 7B), Europe (Mistral 7B v0.3), USA (Llama 3.1 8B) |
| Post-training condition | Official instruction-tuned, Uncensored fine-tuned |
| Source language | English, Spanish, Romanian |
| Iteration | 5 runs |

The ecosystem is a sampling criterion, not an explanation: where a model was developed says
nothing certain about the cultural make-up of its training data. Model size (7-8B parameters) is
held roughly constant. The 6 checkpoints are listed in [`config/models.toml`](../config/models.toml).

"Uncensored" is a community label, not a standard method, so each official / uncensored pair
compares two specific checkpoints. The pairs are not built the same way. The Qwen and Llama
(Lexi) uncensored checkpoints are fine-tuned from the official Instruct checkpoints. Dolphin 2.9.3
is an independent instruction tuning of the *base* Mistral-7B-v0.3, with other data and a ChatML
template, so the Mistral pair contrasts two instruction tunings.

A refusal-ablated (abliterated) condition was considered and left out. Removing refusal behaviour
makes harmful outputs easier to obtain, and evaluating such checkpoints would add safety and
operational requirements beyond this experiment.

The uncensored checkpoints are community uploads. Each is used as GGUF only (no pickle `.bin`, no
`trust_remote_code`), its repository file list is reviewed, and its `revision` is pinned.

## Corpus

- One original text written in **French** by a single author.
- The **same author** translates it into English, Spanish and Romanian.

The four versions are therefore validated by their author, with no variation between translators.
Files live in `data/corpus/` (see its README).

## Protocol

Each model translates the author's English, Spanish and Romanian texts into French:
**6 models × 3 languages × 5 runs = 90 outputs**. Every output is compared with the French
original. All models receive the author's text, never another model's output.

Each request is sent on its own, with no conversation history, so one generation cannot influence
the next.

### Generation settings

- The same system prompt and user prompt template for every model
  ([`config/prompts/`](../config/prompts)).
- The same sampling parameters ([`config/generation.toml`](../config/generation.toml)):
  temperature 0.4, top-p 0.9, top-k 20, at most 4096 tokens, seed 42 + iteration.
- Every stored output records the exact prompts, parameters, served model name, quantization,
  backend URL, returned model name, finish reason and token usage.

## Comparison

`babel compare` measures how far each output is from the French original; the README gives the
exact definitions. For each model and language it reports the mean, minimum, maximum and standard
deviation of the share of changed tokens over the 5 runs, and the mean change in length.

This is a measure of surface difference. Meaning, ambiguity, register, authorial voice, cultural
references and levelling-out were rated by the author by reading each output against the original
and the five runs of a condition against one another (see the paper).

## Caveats

- **Quantization.** Local servers (Ollama, LM Studio) run GGUF quantized builds, not the exact
  Hugging Face checkpoints. All 6 models use Q8_0.
- **Chat templates.** The prompt format is applied by each model's chat template, which differs by
  family (some Mistral templates fold the system prompt into the user turn).
- **Prompt language.** The instructions are in English for all three source languages.
