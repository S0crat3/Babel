from pathlib import Path

from babel_llm.application.analysis import ComparisonPair
from babel_llm.application.compare import diff_pair
from babel_llm.infra.html_report import write_report


def test_report_escapes_text_and_lists_every_trial(tmp_path: Path) -> None:
    diffs = [
        diff_pair(ComparisonPair("back-translation:m:ro:0", "a <b>", "a <script>x</script>")),
        diff_pair(ComparisonPair("other:m:en:1", "same", "same")),
    ]
    path = tmp_path / "out" / "report.html"

    write_report(path, diffs)

    html = path.read_text(encoding="utf-8")
    assert "<script>x</script>" not in html
    assert "&lt;" in html
    assert 'value="back-translation:m"' in html
    assert 'value="other:m"' in html
    assert 'value="ro"' in html
    assert 'value="en"' in html
    assert 'id="back-translation:m:ro:0"' in html
    assert 'data-changed="0%"' in html


def test_model_and_language_options_are_sorted_alphabetically(tmp_path: Path) -> None:
    path = tmp_path / "report.html"
    diffs = [
        diff_pair(ComparisonPair("s:zeta:ro:0", "a", "a")),
        diff_pair(ComparisonPair("s:alpha:en:0", "a", "a")),
    ]

    write_report(path, diffs)

    html = path.read_text(encoding="utf-8")
    assert html.index('value="s:alpha"') < html.index('value="s:zeta"')
    assert html.index('value="en"') < html.index('value="ro"')


def test_report_prints_every_trial_landscape_with_labelled_title(tmp_path: Path) -> None:
    path = tmp_path / "report.html"

    write_report(path, [diff_pair(ComparisonPair("back-translation:m:ro:0", "a b", "a c"))])

    html = path.read_text(encoding="utf-8")
    assert "Model: m · Language: ro · Iteration: 0 · 50% changed" in html
    assert "size: A4 landscape" in html
    assert 'id="print"' in html


def test_unaligned_trial_note_is_inside_table_header(tmp_path: Path) -> None:
    path = tmp_path / "report.html"

    write_report(path, [diff_pair(ComparisonPair("back-translation:m:ro:0", "a\n\nb", "a b"))])

    html = path.read_text(encoding="utf-8")
    assert html.index("<thead>") < html.index("Paragraph counts differ") < html.index("</thead>")


def test_report_has_side_by_side_and_metrics_tabs(tmp_path: Path) -> None:
    path = tmp_path / "report.html"

    write_report(path, [diff_pair(ComparisonPair("back-translation:m:ro:0", "a b", "a c"))])

    html = path.read_text(encoding="utf-8")
    assert 'role="tabpanel" id="diff"' in html
    assert 'role="tabpanel" id="metrics" hidden' in html
    assert html.count('role="tab" aria-controls=') == 2


def test_metrics_tab_lists_every_trial_with_link_and_summary(tmp_path: Path) -> None:
    path = tmp_path / "report.html"
    diffs = [
        diff_pair(ComparisonPair("back-translation:m:ro:0", "a b", "a b")),
        diff_pair(ComparisonPair("back-translation:m:ro:1", "a b", "a c d")),
    ]

    write_report(path, diffs)

    metrics = path.read_text(encoding="utf-8").split('id="metrics"')[1]
    assert 'href="#back-translation:m:ro:0"' in metrics
    assert 'href="#back-translation:m:ro:1"' in metrics
    assert "+50%" in metrics  # length change of the second trial
    summary = metrics.split("Every output")[0]
    assert '<td class="num" data-v="2">2</td>' in summary  # two runs of back-translation:m:ro
