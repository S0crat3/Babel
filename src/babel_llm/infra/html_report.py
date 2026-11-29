"""Self-contained HTML page with two tabs: each output next to its reference with changes
highlighted, and a metrics table comparing every output."""

from collections.abc import Sequence
from html import escape
from itertools import groupby
from pathlib import Path

from babel_llm.application.compare import PairDiff, Segment, Summary, summarize


def write_report(path: Path, diffs: Sequence[PairDiff]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    ids = [d.trial_id.split(":") for d in diffs]
    models = "".join(
        f'<optgroup label="{escape(stage)}">'
        + "".join(
            f'<option value="{escape(stage)}:{escape(model)}">{escape(model)}</option>'
            for _, model in group
        )
        + "</optgroup>"
        for stage, group in groupby(sorted({(i[0], i[1]) for i in ids}), key=lambda p: p[0])
    )
    languages = "".join(
        f'<option value="{escape(lang)}">{escape(lang)}</option>'
        for lang in sorted({i[2] for i in ids})
    )
    sections = "".join(_section(d) for d in diffs)
    # {metrics} before {sections}: output text could contain the literal "{metrics}"
    path.write_text(
        _PAGE.replace("{models}", models)
        .replace("{languages}", languages)
        .replace("{metrics}", _metrics(diffs))
        .replace("{sections}", sections),
        encoding="utf-8",
    )


def _section(diff: PairDiff) -> str:
    note = (
        ""
        if diff.aligned
        else '<tr><th colspan="2" class="note">'
        "Paragraph counts differ, so the texts are shown as one block.</th></tr>"
    )
    rows = "".join(
        f'<tr class="row"><td class="ref">{_segments(r.reference, "del")}</td>'
        f'<td class="out">{_segments(r.output, "ins")}</td></tr>'
        for r in diff.rows
    )
    stage, model, language, iteration = diff.trial_id.split(":")
    title = (
        f"{stage} — Model: {model} · Language: {language} · Iteration: {iteration}"
        f" · {diff.changed:.0%} changed"
    )
    # A real <thead> so print repeats the trial title on every page of a long trial.
    # The note lives there too: before the table it got stranded alone on a printed page.
    return (
        f'<section id="{escape(diff.trial_id)}" data-changed="{diff.changed:.0%}" hidden>'
        f'<table><thead><tr><th colspan="2" class="trial-title">{escape(title)}</th></tr>{note}'
        '<tr class="row head"><th>Reference</th><th>Output</th></tr></thead>'
        f"<tbody>{rows}</tbody></table></section>"
    )


def _metrics(diffs: Sequence[PairDiff]) -> str:
    summary = "".join(_summary_row(s) for s in summarize(diffs))
    trials = "".join(_trial_row(d) for d in diffs)
    return (
        '<p class="note">% changed: share of words and punctuation that differ from the'
        " reference. Length: output words relative to the reference. Edits: separate changed"
        " passages. Std dev: spread across iterations, lower is more stable.</p>"
        "<h2>By model and language</h2>"
        + _table(
            (
                "Stage",
                "Model",
                "Language",
                "Runs",
                "Mean % changed",
                "Min",
                "Max",
                "Std dev",
                "Mean length",
            ),
            summary,
        )
        + "<h2>Every output</h2>"
        + _table(
            (
                "Stage",
                "Model",
                "Language",
                "Iteration",
                "% changed",
                "Reference words",
                "Output words",
                "Length",
                "Edits",
                "Paragraphs",
            ),
            trials,
        )
    )


def _table(headers: Sequence[str], rows: str) -> str:
    head = "".join(
        f'<th scope="col"><button type="button">{escape(h)}</button></th>' for h in headers
    )
    return (
        f'<div class="scroll"><table><thead><tr>{head}</tr></thead>'
        f"<tbody>{rows}</tbody></table></div>"
    )


def _summary_row(s: Summary) -> str:
    return (
        f"<tr><td>{escape(s.stage)}</td><td>{escape(s.model)}</td><td>{escape(s.language)}</td>"
        f"{_num(s.count, str(s.count))}{_bar(s.mean_changed)}"
        f"{_num(s.min_changed, f'{s.min_changed:.0%}')}"
        f"{_num(s.max_changed, f'{s.max_changed:.0%}')}"
        f"{_num(s.stdev_changed, f'{s.stdev_changed:.1%}')}"
        f"{_num(s.mean_length_change, _signed(s.mean_length_change))}</tr>"
    )


def _trial_row(d: PairDiff) -> str:
    stage, model, language, iteration = d.trial_id.split(":")
    return (
        f"<tr><td>{escape(stage)}</td><td>{escape(model)}</td><td>{escape(language)}</td>"
        f'<td class="num" data-v="{escape(iteration)}"><a href="#{escape(d.trial_id)}"'
        f' title="Open side by side">{escape(iteration)}</a></td>{_bar(d.changed)}'
        f"{_num(d.reference_words, str(d.reference_words))}"
        f"{_num(d.output_words, str(d.output_words))}"
        f"{_num(d.length_change, _signed(d.length_change))}{_num(d.edits, str(d.edits))}"
        f"<td>{'kept' if d.aligned else 'changed'}</td></tr>"
    )


def _num(value: float, text: str) -> str:
    return f'<td class="num" data-v="{value}">{text}</td>'


def _signed(share: float) -> str:
    # + 0.0 turns -0.0 into 0.0 so a rounded tiny drop prints "+0%", not "-0%"
    return f"{round(share, 2) + 0.0:+.0%}"


def _bar(share: float) -> str:
    return f'<td class="num bar" style="--pct: {share:.1%}" data-v="{share}">{share:.0%}</td>'


def _segments(segments: Sequence[Segment], kind: str) -> str:
    # Trailing whitespace stays outside the highlight; an empty side becomes a thin "gap" marker.
    return "".join(
        escape(s.text)
        if s.span is None
        else f'<mark class="{kind if s.text else "gap"}" data-span="{s.span}">'
        f"{escape(s.text.rstrip())}</mark>{escape(s.text[len(s.text.rstrip()) :])}"
        for s in segments
    )


_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Babel compare</title>
<style>
:root {
  color-scheme: light dark;
  --paper: oklch(98.5% 0.006 85);
  --ink: oklch(24% 0.015 60);
  --muted: oklch(48% 0.02 60);
  --rule: oklch(89% 0.012 80);
  --del: oklch(88% 0.07 25);
  --del-hot: oklch(78% 0.12 25);
  --ins: oklch(90% 0.08 150);
  --ins-hot: oklch(80% 0.13 150);
  --gap: oklch(55% 0.16 25);
  --focus: oklch(55% 0.14 250);
}
@media (prefers-color-scheme: dark) {
  :root {
    --paper: oklch(20% 0.01 70);
    --ink: oklch(91% 0.012 80);
    --muted: oklch(70% 0.02 75);
    --rule: oklch(32% 0.012 70);
    --del: oklch(38% 0.09 25);
    --del-hot: oklch(50% 0.14 25);
    --ins: oklch(38% 0.08 150);
    --ins-hot: oklch(50% 0.13 150);
    --gap: oklch(72% 0.15 25);
  }
}
* { box-sizing: border-box; }
::selection { background: var(--focus); color: var(--paper); }
body {
  margin: 0; background: var(--paper); color: var(--ink);
  font: 1.0625rem/1.65 "Iowan Old Style", Charter, "Palatino Linotype", Georgia, serif;
}
header {
  position: sticky; top: 0; z-index: 1; background: var(--paper);
  border-bottom: 1px solid var(--rule);
  display: flex; flex-wrap: wrap; gap: 0.75rem 1.5rem; align-items: center;
  padding: 0.75rem clamp(1rem, 4vw, 3rem);
  font: 0.875rem/1.4 system-ui, sans-serif;
}
header h1 { font-size: 1rem; margin: 0; letter-spacing: -0.01em; }
label { display: flex; gap: 0.5rem; align-items: center; color: var(--muted); }
select {
  font: inherit; color: var(--ink); background: var(--paper);
  border: 1px solid var(--rule); border-radius: 6px; padding: 0.35rem 0.5rem; max-width: 100%;
}
button {
  font: inherit; color: var(--ink); background: var(--paper); cursor: pointer;
  border: 1px solid var(--rule); border-radius: 6px; padding: 0.35rem 0.75rem;
}
select:focus-visible, button:focus-visible, a:focus-visible {
  outline: 2px solid var(--focus); outline-offset: 2px;
}
a { color: var(--focus); }
[role="tablist"] { display: flex; gap: 1rem; }
[role="tab"] {
  border: 0; border-bottom: 2px solid transparent; border-radius: 0; padding: 0.35rem 0;
  background: none; color: var(--muted);
}
[role="tab"][aria-selected="true"] { color: var(--ink); border-bottom-color: var(--ink); }
.controls { display: contents; }
/* The hash names a panel or trial, so the browser scrolls to it: keep the page at the top. */
[role="tabpanel"], #diff section { scroll-margin-top: 100vh; }
body[data-tab="metrics"] .controls { display: none; }
.legend { display: flex; gap: 1rem; color: var(--muted); margin-left: auto; }
main { padding: 0 clamp(1rem, 4vw, 3rem) 4rem; max-width: 96rem; margin: 0 auto; }
.row {
  display: grid; grid-template-columns: 1fr 1fr; gap: clamp(1.5rem, 4vw, 4rem);
  padding: 1rem 0; border-bottom: 1px solid var(--rule);
}
.row > * { white-space: pre-wrap; overflow-wrap: anywhere; max-width: 70ch; }
#diff :is(table, thead, tbody) { display: block; }
#diff :is(th, td) { padding: 0; text-align: left; font-weight: inherit; }
#metrics { font: 0.875rem/1.4 system-ui, sans-serif; padding-top: 0.5rem; }
#metrics h2 { font-size: 1rem; margin: 2rem 0 0.5rem; letter-spacing: -0.01em; }
.scroll { overflow-x: auto; }
#metrics table { border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums; }
#metrics :is(th, td) {
  padding: 0.4rem 0.75rem; border-bottom: 1px solid var(--rule);
  text-align: left; white-space: nowrap;
}
#metrics th { vertical-align: bottom; }
#metrics th button {
  border: 0; padding: 0; background: none; color: var(--muted);
  font: 600 0.75rem/1.2 system-ui, sans-serif; letter-spacing: 0.04em; text-transform: uppercase;
}
#metrics th[aria-sort="ascending"] button::after { content: " ↑"; }
#metrics th[aria-sort="descending"] button::after { content: " ↓"; }
#metrics .num { text-align: right; }
#metrics .bar {
  min-width: 9rem;
  background: linear-gradient(var(--del-hot), var(--del-hot)) no-repeat;
  background-position: left 0.75rem bottom 0.3rem;
  background-size: calc(var(--pct) * 0.8) 3px;
}
#metrics tbody tr:hover { background: color-mix(in oklch, var(--rule) 45%, transparent); }
.head {
  padding: 1.25rem 0 0.5rem;
  font: 600 0.75rem/1 system-ui, sans-serif; letter-spacing: 0.06em; text-transform: uppercase;
  color: var(--muted);
}
.note { font: 0.875rem/1.4 system-ui, sans-serif; color: var(--muted); margin: 1.25rem 0 0; }
mark { color: var(--ink); border-radius: 3px; padding: 0.05em 0.1em; transition: background 120ms; }
mark.del, .legend .del { background: var(--del); }
mark.ins, .legend .ins { background: var(--ins); }
mark.del.hot { background: var(--del-hot); }
mark.ins.hot { background: var(--ins-hot); }
mark.gap {
  display: inline-block; width: 2px; height: 1.1em; padding: 0; margin: 0 0.1em;
  border-radius: 0; background: var(--gap); vertical-align: text-bottom;
}
mark.gap.hot { width: 4px; }
@media (max-width: 44rem) {
  .row { grid-template-columns: 1fr; gap: 0.5rem; }
  .row .out { padding-top: 0.5rem; border-top: 1px dashed var(--rule); }
  .head { display: none; }
  .legend { margin-left: 0; }
}
.trial-title { display: none; }
@page { size: A4 landscape; margin: 12mm; }
@media print {
  :root {
    --paper: #fff; --ink: #000; --muted: #555; --rule: #ccc;
    --del: oklch(88% 0.07 25); --ins: oklch(90% 0.08 150); --gap: oklch(55% 0.16 25);
  }
  body { font-size: 10pt; line-height: 1.45; }
  header { display: none; }
  main { padding: 0; max-width: none; }
  main section, main section[hidden] { display: block; }
  main section + section { break-before: page; }
  table { display: table; width: 100%; border-collapse: collapse; }
  thead { display: table-header-group; }
  tbody { display: table-row-group; }
  .trial-title {
    display: table-cell; padding-bottom: 0.25rem;
    font: 600 10pt/1.3 system-ui, sans-serif;
  }
  .row { display: table-row; break-inside: avoid; }
  .row:only-child { break-inside: auto; }
  .row > * {
    display: table-cell; width: 50%; max-width: none;
    padding: 0.5rem 1.5rem 0.5rem 0; border-bottom: 1px solid var(--rule);
  }
  mark, #metrics .bar { print-color-adjust: exact; -webkit-print-color-adjust: exact; }
  #metrics { font-size: 8pt; }
  #metrics tr { break-inside: avoid; }
}
</style>
</head>
<body>
<header>
  <h1>Babel compare</h1>
  <div role="tablist">
    <button type="button" role="tab" aria-controls="diff" aria-selected="true">Side by side</button>
    <button type="button" role="tab" aria-controls="metrics" aria-selected="false">Metrics</button>
  </div>
  <div class="controls">
    <label>Model <select id="model">{models}</select></label>
    <label>Language <select id="language">{languages}</select></label>
    <label>Iteration <select id="iteration"></select></label>
    <button type="button" id="print">Print all</button>
    <div class="legend">
      <span><mark class="del">removed</mark> in reference</span>
      <span><mark class="ins">added</mark> in output</span>
    </div>
  </div>
</header>
<main>
<div role="tabpanel" id="diff">{sections}</div>
<div role="tabpanel" id="metrics" hidden>{metrics}</div>
</main>
<script>
const [model, language, iteration] = ["model", "language", "iteration"].map((id) =>
  document.getElementById(id)
);
const sections = [...document.querySelectorAll("main section")];
// Rebuild iterations for the chosen model + language, keeping the current one when it exists.
const fill = () => {
  const prefix = `${model.value}:${language.value}:`;
  const kept = iteration.value;
  const found = sections
    .filter((s) => s.id.startsWith(prefix))
    .map((s) => [s.id.slice(prefix.length), s.dataset.changed])
    .sort((a, b) => Number(a[0]) - Number(b[0]));
  iteration.replaceChildren(
    ...found.map(([it, changed]) => new Option(`${it} — ${changed} changed`, it))
  );
  if (!found.length) iteration.add(new Option("no trial", "", true, true));
  iteration.disabled = !found.length;
  if (found.some(([it]) => it === kept)) iteration.value = kept;
};
const show = () => {
  const id = iteration.value && `${model.value}:${language.value}:${iteration.value}`;
  for (const s of sections) s.hidden = s.id !== id;
  history.replaceState(null, "", id ? "#" + encodeURIComponent(id) : location.pathname);
};
const tabs = [...document.querySelectorAll('[role="tab"]')];
const tab = (name) => {
  for (const t of tabs) t.setAttribute("aria-selected", t.getAttribute("aria-controls") === name);
  for (const t of tabs) document.getElementById(t.getAttribute("aria-controls")).hidden =
    t.getAttribute("aria-controls") !== name;
  document.body.dataset.tab = name;
};
for (const t of tabs) {
  t.addEventListener("click", () => {
    const name = t.getAttribute("aria-controls");
    tab(name);
    if (name === "metrics") history.replaceState(null, "", "#metrics");
    else show();
  });
}
model.addEventListener("change", () => (fill(), show()));
language.addEventListener("change", () => (fill(), show()));
iteration.addEventListener("change", show);
// A trial id in the hash (bookmark, or a link from the metrics table) opens it side by side.
const load = () => {
  const hash = decodeURIComponent(location.hash.slice(1));
  scrollTo(0, 0);
  if (hash === "metrics") return tab("metrics");
  tab("diff");
  if (document.getElementById(hash)) {
    const [stage, m, lang, it] = hash.split(":");
    model.value = `${stage}:${m}`;
    language.value = lang;
    fill();
    iteration.value = it;
  } else fill();
  show();
};
addEventListener("hashchange", load);
load();
// Sort a metrics table by the clicked column: numbers by data-v, text alphabetically.
for (const button of document.querySelectorAll("#metrics th button")) {
  button.addEventListener("click", () => {
    const th = button.parentElement;
    const dir = th.getAttribute("aria-sort") === "ascending" ? -1 : 1;
    for (const other of th.parentElement.children) other.removeAttribute("aria-sort");
    th.setAttribute("aria-sort", dir > 0 ? "ascending" : "descending");
    const key = (row) => row.cells[th.cellIndex].dataset.v ?? row.cells[th.cellIndex].textContent;
    const body = th.closest("table").tBodies[0];
    body.append(
      ...[...body.rows].sort((a, b) => {
        const [x, y] = [key(a), key(b)];
        return dir * (isNaN(x) || isNaN(y) ? x.localeCompare(y) : x - y);
      })
    );
  });
}
document.getElementById("print").addEventListener("click", () => print());
let hot = [];
document.addEventListener("mouseover", (e) => {
  hot.forEach((m) => m.classList.remove("hot"));
  const mark = e.target.closest("main mark");
  const twins = `mark[data-span="${mark?.dataset.span}"]`;
  hot = mark ? [...mark.closest("section").querySelectorAll(twins)] : [];
  hot.forEach((m) => m.classList.add("hot"));
});
</script>
</body>
</html>
"""
