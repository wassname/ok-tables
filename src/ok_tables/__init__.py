"""One table description, two renderers. Formatting happens once, in `display`.

GitHub markdown is the master. HTML is a companion view, and needs the `html` extra.
"""
from dataclasses import dataclass, field
from typing import Literal

import polars as pl
from tabulate import tabulate

ARROW = {"up": "↑", "down": "↓", "zero": "→0", None: ""}
BLOCKS = "▁▂▃▄▅▆▇█"


@dataclass
class Col:
    key: str
    header: str
    direction: Literal["up", "down", "zero", None] = None
    decimals: int = 2
    sign: bool = False
    spanner: str | None = None  # only where the bare header is ambiguous: it costs width
    href: str | None = None     # the code that computes the column
    tip: str | None = None      # the definition, shown on hover
    footnote: str | None = None     # a trap the reader must not miss, becomes a footnote


@dataclass
class Table:
    df: pl.DataFrame
    cols: list[Col]
    stub: str                   # the index column
    title: str
    subtitle: str = ""
    source: str = ""
    role: str = "role"          # df column, "candidate" or anything else for a baseline or floor
    footnotes: list[str] = field(default_factory=list)


def spark(values: list[float]) -> str:
    """Row-normalised, so it shows shape and not level. Say so in the tooltip."""
    lo, hi = min(values), max(values)
    unit = [(v - lo) / (hi - lo) for v in values] if hi > lo else [0.5] * len(values)
    return "".join(BLOCKS[round(u * 7)] for u in unit)


def _best(col: pl.Series, direction: str | None) -> float | None:
    """None when the best value covers over half the column, where bolding it says nothing."""
    if direction is None:
        return None
    best = col.min() if direction == "down" else col.max()
    return best if (col == best).sum() * 2 <= len(col) else None


def display(t: Table) -> tuple[list[str], list[list[str]], list[str]]:
    """Headers, rows, and link definitions. The only place numbers become strings."""
    marks = [_best(t.df[c.key], c.direction) for c in t.cols]
    fn_no = {c.key: i + 1 for i, c in enumerate(c for c in t.cols if c.footnote)}

    headers, defs = [t.stub], []
    for c in t.cols:
        h = f"{c.spanner} {c.header}" if c.spanner else c.header
        h += ARROW[c.direction]
        if c.href:
            h = f"[{h}][{c.key}]"  # reference style: inline links pad every row in the column
            defs.append(f'[{c.key}]: {c.href} "{c.tip}"')
        if c.footnote:
            h += f"[^{fn_no[c.key]}]"
        headers.append(h)

    rows = []
    for r in t.df.iter_rows(named=True):
        name = r[t.stub] if r[t.role] == "candidate" else f"*{r[t.stub]}*"
        out = [name]
        for c, best in zip(t.cols, marks):
            v = r[c.key]
            s = f"{v:+.{c.decimals}f}" if c.sign else (f"{v:.{c.decimals}f}" if isinstance(v, float) else str(v))
            out.append(f"**{s}**" if best is not None and v == best else s)
        rows.append(out)
    return headers, rows, defs


def to_markdown(t: Table) -> str:
    headers, rows, defs = display(t)
    align = ["left"] + ["right" if c.direction else "left" for c in t.cols]
    parts = [f"## {t.title}", ""]
    if t.subtitle:
        parts += [f"*{t.subtitle}*", ""]
    parts += [tabulate(rows, headers=headers, tablefmt="pipe", colalign=align, disable_numparse=True), ""]
    if defs:
        parts += ["\n".join(defs), ""]
    if t.source:
        parts += [f"<sub>Table: {t.source}</sub>", ""]
    for i, c in enumerate(c for c in t.cols if c.footnote):
        parts += [f"[^{i + 1}]: {c.footnote}", ""]
    for i, footnote in enumerate(t.footnotes, start=1 + sum(1 for c in t.cols if c.footnote)):
        parts += [f"[^{i}]: {footnote}", ""]
    return "\n".join(parts)


def to_html(t: Table):
    """Needs `pip install ok-tables[html]`. Adds the two things markdown cannot do: spanners, shading."""
    from great_tables import GT, html, loc, style

    headers, rows, _ = display(t)
    disp = pl.DataFrame({h: [r[i] for r in rows] for i, h in enumerate([t.stub] + [c.key for c in t.cols])})

    gt = (GT(disp, rowname_col=t.stub)
          .tab_header(title=t.title, subtitle=t.subtitle)
          .fmt_markdown(columns=[c.key for c in t.cols])
          .cols_label(**{c.key: html(f'<abbr title="{c.tip}">{c.header}{ARROW[c.direction]}</abbr>' if c.tip
                                     else f"{c.header}{ARROW[c.direction]}") for c in t.cols})
          .cols_align(align="right", columns=[c.key for c in t.cols if c.direction])
          .opt_row_striping())
    for label in dict.fromkeys(c.spanner for c in t.cols if c.spanner):
        gt = gt.tab_spanner(label=label, columns=[c.key for c in t.cols if c.spanner == label])
    for c in t.cols:
        if c.footnote:
            gt = gt.tab_footnote(footnote=c.footnote, locations=loc.column_labels(columns=c.key))
    non_candidates = [i for i, r in enumerate(t.df[t.role]) if r != "candidate"]
    if non_candidates:
        gt = gt.tab_style(style.text(color="#888"), loc.body(rows=non_candidates))
    return gt.tab_source_note(t.source) if t.source else gt
