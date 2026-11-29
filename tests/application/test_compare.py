from babel_llm.application.analysis import ComparisonPair
from babel_llm.application.compare import Segment, diff_pair, summarize


def _changed(segments: tuple[Segment, ...]) -> list[str]:
    return [s.text for s in segments if s.span is not None]


def test_identical_texts_have_no_changed_spans() -> None:
    diff = diff_pair(ComparisonPair("t", "Un texte.\n\nDeux.", "Un texte.\n\nDeux."))

    assert all(_changed(row.reference) == [] for row in diff.rows)
    assert diff.changed == 0


def test_one_reference_phrase_rewritten_into_several_words_is_a_single_span() -> None:
    diff = diff_pair(
        ComparisonPair(
            "t", "Je vous écris à cœur ouvert, avec", "Je vous écris du fond du cœur, avec"
        )
    )

    [row] = diff.rows
    assert _changed(row.reference) == ["à cœur ouvert"]
    assert _changed(row.output) == ["du fond du cœur"]
    assert row.reference[1].span == row.output[1].span
    assert "".join(s.text for s in row.reference) == "Je vous écris à cœur ouvert, avec"


def test_insertion_leaves_an_empty_marker_on_the_reference_side() -> None:
    [row] = diff_pair(ComparisonPair("t", "le chat dort", "le gros chat dort")).rows

    assert _changed(row.reference) == [""]
    assert _changed(row.output) == ["gros "]


def test_paragraphs_align_row_by_row_when_counts_match() -> None:
    diff = diff_pair(ComparisonPair("t", "Un.\n\nDeux.\n\nTrois.", "Un.\n\nDeux!\n\nTrois."))

    assert diff.aligned
    assert len(diff.rows) == 3
    assert _changed(diff.rows[1].output) == ["!"]


def test_paragraph_count_mismatch_falls_back_to_one_row() -> None:
    diff = diff_pair(ComparisonPair("t", "Un.\n\nDeux.", "Un. Deux."))

    assert not diff.aligned
    assert len(diff.rows) == 1


def test_diff_counts_words_and_separate_edits() -> None:
    diff = diff_pair(
        ComparisonPair(
            "t", "le chat dort sur le tapis rouge.", "le gros chat dort sur le tapis bleu."
        )
    )

    assert diff.reference_words == 7
    assert diff.output_words == 8
    assert diff.edits == 2


def test_summary_groups_iterations_of_one_model_and_language() -> None:
    diffs = [
        diff_pair(ComparisonPair("back-translation:m:ro:0", "a b", "a b")),
        diff_pair(ComparisonPair("back-translation:m:ro:1", "a b", "a c")),
        diff_pair(ComparisonPair("back-translation:m:en:0", "a b", "a c")),
    ]

    ro, en = sorted(summarize(diffs), key=lambda s: s.language, reverse=True)

    assert (ro.stage, ro.model, ro.language, ro.count) == ("back-translation", "m", "ro", 2)
    assert ro.mean_changed == 0.25
    assert (ro.min_changed, ro.max_changed) == (0, 0.5)
    assert ro.stdev_changed == 0.25
    assert en.count == 1
    assert en.stdev_changed == 0
