"""Compile a great-tables GT into GitHub markdown.

You build a GT the normal way. `to_markdown` reads the built table, so every fmt_* you
called has already been applied and the two outputs cannot disagree. Bold, italic, and
muted colour (as `<sub>`) survive; shading and merged cells stay HTML-only.
"""
from collections.abc import Sequence
import re

from great_tables import GT, html
from tabulate import tabulate

BLOCKS = "▁▂▃▄▅▆▇█"
PARTIALS = ["", "▏", "▎", "▍", "▌", "▋", "▊", "▉"]
ARROW = {"up": "↑", "down": "↓", "zero": "→0"}
ANCHOR = re.compile(r'<a href="([^"]*)" title="([^"]*)">(.*?)</a>')
NUMERIC = re.compile(r"[-+−]?[$£€¥]?[\d,]*\.?\d+\s*[%KMBT]?")  # also currency and compact
SUB_TAG = re.compile(r"</?sub>")


def spark(values: list[float]) -> str:
    """A sparkline column, normalised per row, so it shows shape and not level. Say so."""
    lo, hi = min(values), max(values)
    unit = [(v - lo) / (hi - lo) for v in values] if hi > lo else [0.5] * len(values)
    return "".join(BLOCKS[round(u * 7)] for u in unit)


def bar(value: float, width: int = 10) -> str:
    """A proportion as a bar, for the markdown answer to gt-extras' gt_plt_bar. 0.0 to 1.0."""
    eighths = round(max(0.0, min(1.0, value)) * width * 8)
    return "█" * (eighths // 8) + PARTIALS[eighths % 8]


def whisker(val: float, lo: float, hi: float, domain: tuple[float, float], width: int = 19) -> str:
    """A shared-scale inline CI track in monospace backticks, so level and overlap scan vertically."""
    a, b = domain
    if a >= b:
        raise ValueError(f"domain must satisfy lo < hi, got {domain}")
    if width < 3:
        raise ValueError(f"width must be >= 3, got {width}")
    pos = lambda x: round(max(0.0, min(1.0, (x - a) / (b - a))) * (width - 1))
    i_lo, i_v, i_hi = pos(lo), pos(val), pos(hi)
    chars = ["·"] * width
    if a < 0 < b:
        chars[pos(0.0)] = "┆"
    for i in range(i_lo, i_hi + 1):
        chars[i] = "─"
    chars[i_lo], chars[i_hi] = "├", "┤"
    chars[i_v] = "●"
    return "`" + "".join(chars) + "`"


def subrow(label: str) -> str:
    """Indent an ablation or variant row under its parent without adding a parent column."""
    return f"&nbsp;&nbsp;↳ {label}"


def cols_rank(gt: GT, *, exclude_rows: Sequence[int] | None = None, **direction: str) -> GT:
    """Arrow on the header, and bold on the best cell. `cols_rank(gt, sel="up", off="down")`.

    Skips the bold when the best value covers over half the ranked rows, where it says nothing.
    Pass `exclude_rows` (e.g. baselines/floors) so a trivial null does not steal bold on `down`/`zero`.
    """
    from great_tables import loc, style

    skip = set(exclude_rows or ())
    for col, d in direction.items():
        if d not in ARROW:
            raise ValueError(f"direction for {col!r} must be one of {tuple(ARROW)}, got {d!r}")
        values = list(gt._tbl_data[col])
        candidates = [(i, v) for i, v in enumerate(values) if i not in skip and v is not None]
        gt = gt.cols_label(**{col: f"{_label(gt, col)}{ARROW[d]}"})
        if not candidates:
            continue
        if d == "down":
            best = min(v for _, v in candidates)
            rows = [i for i, v in candidates if v == best]
        elif d == "zero":
            best = min(abs(v) for _, v in candidates)
            rows = [i for i, v in candidates if abs(v) == best]
        else:
            best = max(v for _, v in candidates)
            rows = [i for i, v in candidates if v == best]
        if len(rows) * 2 <= len(candidates):
            gt = gt.tab_style(style.text(weight="bold"), loc.body(columns=col, rows=rows))
    return gt


def cols_tip(gt: GT, **links: tuple[str, str]) -> GT:
    """Hover definition and click-through. `cols_tip(gt, sel=("score.py#L42", "on minus off"))`.

    Call after `cols_rank`, so the arrow ends up inside the link. In HTML this is a plain
    anchor with a title; in markdown it becomes a reference-style link, because an inline
    one runs past 100 characters and pads every row below it.
    """
    return gt.cols_label(**{col: html(f'<a href="{href}" title="{tip}">{_label(gt, col)}</a>')
                            for col, (href, tip) in links.items()})


def _text(value) -> str:
    """Unwrap md() and html(), whose str() is a repr. Their markdown is what we want anyway."""
    return str(getattr(value, "text", value))


def _label(gt: GT, col: str) -> str:
    return _text(next(c.column_label for c in gt._boxhead if c.var == col))


def _at(frame, col: str, i: int):
    """By position. A filtered pandas frame keeps its old labels, so `series[i]` would miss."""
    series = frame[col]
    return series.iloc[i] if hasattr(series, "iloc") else series[i]


def _cell(value, mark: tuple[str, str]) -> str:
    """A pipe would end the column, and great-tables' unicode minus would not match a grep for -."""
    text = str(value).replace("|", r"\|").replace("−", "-")
    left, right = mark
    return f"{left}{text}{right}"


def _marks(gt: GT, stub: str | None) -> dict[tuple[int, str], tuple[str, str]]:
    """Bold, italic, and muted colour (`<sub>`) per cell. Shading has no markdown form."""
    out = {}
    for s in gt._styles:
        for cell in s.styles:
            mark = None
            if getattr(cell, "weight", None) == "bold":
                mark = ("**", "**")
            elif getattr(cell, "style", None) == "italic":
                mark = ("*", "*")
            elif getattr(cell, "color", None):
                mark = ("<sub>", "</sub>")  # muted HTML text maps to GFM's only subordinate text tag
            if mark and s.rownum is not None:
                out[(s.rownum, s.colname or stub)] = mark  # loc.stub() carries no column name
    return out


def _strip_marks(cell: str) -> str:
    return SUB_TAG.sub("", cell).strip("*")


def to_markdown(gt: GT, *, group_style: str = "label") -> str:
    if group_style not in ("label", "blank"):
        raise ValueError(f"group_style must be 'label' or 'blank', got {group_style!r}")
    built = gt._build_data(context="html")
    body = built._body.body
    boxhead = [c for c in gt._boxhead if c.type.name in ("default", "stub")]
    stub = next((c.var for c in gt._boxhead if c.type.name == "stub"), None)
    cols = [c.var for c in boxhead if c.var != stub]
    spanner = {v: s.spanner_label for s in gt._spanners for v in s.vars}
    marks = _marks(gt, stub)

    notes = [(f.colname, f.footnotes[0]) for f in gt._footnotes if f.colname]
    fn_no = {col: i + 1 for i, (col, _) in enumerate(notes)}

    headers = [_text(gt._stubhead or stub)] if stub else []
    defs = []
    for col in cols:
        h = _label(gt, col)
        if m := ANCHOR.search(h):
            href, tip, text = m.groups()
            h = f"[{' '.join(filter(None, [spanner.get(col), text]))}][{col}]"
            defs.append(f'[{col}]: {href} "{tip}"')
        elif col in spanner:
            h = f"{spanner[col]} {h}"
        if col in fn_no:
            h += f"[^{fn_no[col]}]"
        headers.append(h)

    group = next((c.var for c in gt._boxhead if c.type.name == "row_group"), None)
    off = 1 if stub else 0
    rows, seen = [], None
    for i in range(len(body)):
        if group and (g := _at(gt._tbl_data, group, i)) != seen:
            if group_style == "label":
                rows.append([f"**{g}**"] + [""] * len(cols))  # markdown has no row groups, so label a row
            elif seen is not None:
                rows.append([""] * (len(cols) + off))          # blank separator row between groups
            seen = g
        out = [_cell(_at(gt._tbl_data, stub, i), marks.get((i, stub), ("", "")))] if stub else []
        for col in cols:
            v = _at(body, col, i)  # great-tables only fills the body where a fmt_* ran
            out.append(_cell(_at(gt._tbl_data, col, i) if v is None else v, marks.get((i, col), ("", ""))))
        rows.append(out)

    # align off the rendered strings, so pandas and polars behave the same
    numeric = [bool(vals := [_strip_marks(r[j + off]) for r in rows if _strip_marks(r[j + off])])
               and all(NUMERIC.fullmatch(c) for c in vals)
               for j in range(len(cols))]
    align = ["left"] * off + ["right" if n else "left" for n in numeric]
    parts = []
    if gt._heading.title:
        parts += [f"### Table: {_text(gt._heading.title)}", ""]  # labelled like a paper, and deep enough not to outrank the page
    if gt._heading.subtitle:
        parts += [f"*{_text(gt._heading.subtitle)}*", ""]
    parts += [tabulate(rows, headers=headers, tablefmt="pipe", colalign=align, disable_numparse=True), ""]
    if defs:
        parts += ["\n".join(defs), ""]
    for note in gt._source_notes:
        parts += [f"<sub>Table: {_text(note)}</sub>", ""]
    for col, text in notes:
        parts += [f"[^{fn_no[col]}]: {text}", ""]
    return "\n".join(parts)
