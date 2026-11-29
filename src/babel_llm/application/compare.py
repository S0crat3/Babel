"""Span-level diff of an output against its reference, for side-by-side reading.

Texts are compared token by token (words and punctuation), but changes are reported as spans:
a ``replace`` may turn one reference word into several output words, and changes separated by a
single unchanged token are merged so that a rephrasing reads as one block.
"""

import itertools
import re
import statistics
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from difflib import SequenceMatcher

from babel_llm.application.analysis import ComparisonPair

# Each token carries its trailing whitespace so a row's segments rebuild the text exactly.
_TOKEN = re.compile(r"\s*(?:\w+|[^\w\s])\s*")
_PARAGRAPH = re.compile(r"\n\s*\n")
# Changes separated by at most this many unchanged tokens are shown as one span.
_MAX_GAP = 1


@dataclass(frozen=True)
class Segment:
    text: str
    span: int | None
    """Shared by the reference and output segments of one change; ``None`` when unchanged."""


@dataclass(frozen=True)
class Row:
    reference: tuple[Segment, ...]
    output: tuple[Segment, ...]


@dataclass(frozen=True)
class PairDiff:
    trial_id: str
    rows: tuple[Row, ...]
    aligned: bool
    """True when paragraphs were paired one to one; otherwise the whole text is one row."""
    changed: float
    """Share of tokens that differ, from 0 (identical) to 1."""
    reference_words: int
    output_words: int
    edits: int
    """Number of separate change spans."""

    @property
    def length_change(self) -> float:
        """Output length relative to the reference, in words: -0.1 means 10% shorter."""
        return self.output_words / self.reference_words - 1 if self.reference_words else 0.0


@dataclass(frozen=True)
class Summary:
    """``changed`` spread across the iterations of one stage, model and language."""

    stage: str
    model: str
    language: str
    count: int
    mean_changed: float
    min_changed: float
    max_changed: float
    stdev_changed: float
    mean_length_change: float


def diff_pair(pair: ComparisonPair) -> PairDiff:
    ref_paragraphs = _PARAGRAPH.split(pair.reference.strip())
    out_paragraphs = _PARAGRAPH.split(pair.output.strip())
    # Paragraphs are paired by position, which only works when both texts have as many.
    aligned = len(ref_paragraphs) == len(out_paragraphs)
    if not aligned:
        ref_paragraphs, out_paragraphs = [pair.reference.strip()], [pair.output.strip()]

    spans = itertools.count()
    rows = tuple(
        _diff_row(a, b, spans) for a, b in zip(ref_paragraphs, out_paragraphs, strict=True)
    )
    ref_keys, out_keys = _keys(_TOKEN.findall(pair.reference)), _keys(_TOKEN.findall(pair.output))
    # autojunk off: it would ignore frequent words in texts of 200+ tokens
    ratio = SequenceMatcher(None, ref_keys, out_keys, False).ratio()
    return PairDiff(
        pair.trial_id,
        rows,
        aligned,
        round(1 - ratio, 4),
        reference_words=_words(ref_keys),
        output_words=_words(out_keys),
        edits=next(spans),  # the counter now holds how many span ids were handed out
    )


def summarize(diffs: Sequence[PairDiff]) -> list[Summary]:
    """One summary per stage, model and language, in trial id order."""
    groups: dict[tuple[str, str, str], list[PairDiff]] = {}
    for diff in diffs:
        stage, model, language, _ = diff.trial_id.split(":")
        groups.setdefault((stage, model, language), []).append(diff)
    return [
        Summary(
            *key,
            count=len(group),
            mean_changed=statistics.mean(changed := [d.changed for d in group]),
            min_changed=min(changed),
            max_changed=max(changed),
            stdev_changed=statistics.pstdev(changed),  # population std dev
            mean_length_change=statistics.mean(d.length_change for d in group),
        )
        for key, group in sorted(groups.items())
    ]


def _diff_row(reference: str, output: str, spans: Iterator[int]) -> Row:
    a, b = _TOKEN.findall(reference), _TOKEN.findall(output)
    merged: list[tuple[str, int, int, int, int]] = []
    for op in SequenceMatcher(None, _keys(a), _keys(b), False).get_opcodes():
        gap = merged[-1] if merged else None
        # change, short equal, change: fold the three into one replace.
        # len >= 2: a leading 1-token equal has no change before it to join
        if (
            op[0] != "equal"
            and len(merged) >= 2
            and gap
            and gap[0] == "equal"
            and gap[2] - gap[1] <= _MAX_GAP
        ):
            merged.pop()
            _, i1, _, j1, _ = merged.pop()
            op = ("replace", i1, op[2], j1, op[4])
        merged.append(op)

    ref: list[Segment] = []
    out: list[Segment] = []
    for tag, i1, i2, j1, j2 in merged:
        span = None if tag == "equal" else next(spans)
        ref.append(Segment("".join(a[i1:i2]), span))
        out.append(Segment("".join(b[j1:j2]), span))
    return Row(tuple(ref), tuple(out))


def _keys(tokens: list[str]) -> list[str]:
    return [t.strip() for t in tokens]


def _words(keys: list[str]) -> int:
    return sum(1 for k in keys if re.match(r"\w", k))
