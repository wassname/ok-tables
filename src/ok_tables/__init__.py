"""Compile a great-tables GT into GitHub markdown.

You build a GT the normal way. `to_markdown` reads the built table, so every fmt_* you
called has already been applied and the two outputs cannot disagree. Bold, italic, and
muted colour (as `<sub>`) survive; shading and merged cells stay HTML-only.
"""
from collections.abc import Callable, Sequence
import math
import re

import polars as pl
from great_tables import GT, html
from tabulate import tabulate

BLOCKS = "▁▂▃▄▅▆▇█"
PARTIALS = ["", "▏", "▎", "▍", "▌", "▋", "▊", "▉"]
ARROW = {"up": "↑", "down": "↓", "zero": "→0"}
ANCHOR = re.compile(r'<a href="([^"]*)" title="([^"]*)">(.*?)</a>')
HTML_LINK = re.compile(r'<a href="([^"]*)"(?:\s+title="([^"]*)")?>(.*?)</a>')
HTML_CODE = re.compile(r"<code>(.*?)</code>")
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


def delta_bar(val: float, max_abs: float, half: int = 7) -> str:
    """Signed diverging bar around a shared `┆=0` axis (inner width `2*half + 1`)."""
    if max_abs <= 0:
        raise ValueError(f"max_abs must be > 0, got {max_abs}")
    if half < 1:
        raise ValueError(f"half must be >= 1, got {half}")
    n = round(min(1.0, abs(val) / max_abs) * half)
    if val >= 0:
        left, right = "·" * half, "█" * n + "·" * (half - n)
    else:
        left, right = "·" * (half - n) + "█" * n, "·" * half
    return f"`{left}┆{right}`"


def axis_header(domain: tuple[float, float], width: int, fmt: str = ".2g") -> str:
    """Monospace axis header aligning `0` directly over `┆` for `delta_bar()` or `whisker()`.

    Uses U+00A0 non-breaking spaces inside backticks so HTML/GFM `<code>` never collapses padding.
    Pass `width=2*half + 1` for `delta_bar(..., half=half)`, or the same `width` as `whisker()`.
    Wrap with `great_tables.md(...)` in `cols_label()` so HTML gets `<code>` too.
    """
    a, b = domain
    if a >= b:
        raise ValueError(f"domain must satisfy lo < hi, got {domain}")
    lo_s = f"{a:{fmt}}"
    hi_s = f"{b:+{fmt}}" if a < 0 < b else f"{b:{fmt}}"
    if len(lo_s) + len(hi_s) + 1 > width:
        raise ValueError(f"width {width} too narrow for labels {lo_s!r} and {hi_s!r}")
    buf = ["\u00a0"] * width
    for i, ch in enumerate(lo_s):
        buf[i] = ch
    for i, ch in enumerate(hi_s):
        buf[width - len(hi_s) + i] = ch
    if a < 0 < b:
        z = round((0.0 - a) / (b - a) * (width - 1))
        if len(lo_s) < z < width - len(hi_s) - 1:
            buf[z] = "0"
    return "`" + "".join(buf) + "`"


def strip(values: Sequence[bool | None], *, on: str = "●", off: str = "○", missing: str = "·") -> str:
    """Per-seed or per-item monochrome status strip in monospace backticks (`●`/`○`/`·`)."""
    return "`" + "".join(missing if v is None else (on if v else off) for v in values) + "`"


def subrow(label: str) -> str:
    """Indent an ablation or variant row under its parent without adding a parent column."""
    return f"&nbsp;&nbsp;↳ {label}"


def _is_missing(value) -> bool:
    if value is None or type(value).__name__ == "NAType":
        return True
    try:
        return math.isnan(value)
    except TypeError:
        return False


def _resolve_rows(gt: GT, selector) -> set[int]:
    """Resolve row selectors matching great-tables: pl.Expr, indices, stub names, or callable."""
    n = len(gt._tbl_data)
    if selector is None or selector is False:
        return set()
    if selector is True:
        return set(range(n))
    if isinstance(selector, pl.Expr):
        if not isinstance(gt._tbl_data, pl.DataFrame):
            raise TypeError(f"Polars expression selector requires a Polars DataFrame, got {type(gt._tbl_data).__name__}")
        return set(gt._tbl_data.with_row_index("__ok_row__").filter(selector)["__ok_row__"].to_list())
    if callable(selector):
        mask = list(selector(gt._tbl_data))
        if len(mask) != n:
            raise ValueError(f"Row selector callable returned {len(mask)} values for {n} rows")
        return {i for i, keep in enumerate(mask) if bool(keep)}
    if isinstance(selector, (int, str)):
        items = [selector]
    elif isinstance(selector, Sequence):
        items = list(selector)
    else:
        raise TypeError(f"Unsupported row selector: {type(selector).__name__}")

    stub = next((c.var for c in gt._boxhead if c.type.name == "stub"), None)
    names = {x for x in items if isinstance(x, str)}
    if names and stub is None:
        raise ValueError("String row selectors require a GT built with rowname_col")
    out: set[int] = set()
    for x in items:
        if isinstance(x, bool):
            raise TypeError("Boolean values are not valid inside a row-selector sequence")
        if isinstance(x, int):
            idx = x if x >= 0 else n + x
            if not 0 <= idx < n:
                raise IndexError(f"Row index {x} out of range for {n} rows")
            out.add(idx)
        elif not isinstance(x, str):
            raise TypeError(f"Unsupported element in row selector: {type(x).__name__}")
    if names:
        out |= {i for i in range(n) if _at(gt._tbl_data, stub, i) in names}
    return out


def cols_muted(gt: GT, columns: str | Sequence[str], *, color: str = "#666666") -> GT:
    """Mute secondary columns (e.g. ±SE, bounds, n): grey in HTML, `<sub>` in Markdown.

    Skips null/NaN cells automatically so missing placeholders (`—`) are never wrapped in `<sub>`.
    """
    from great_tables import loc, style

    cols = [columns] if isinstance(columns, str) else list(columns)
    for col in cols:
        rows = [i for i in range(len(gt._tbl_data)) if not _is_missing(_at(gt._tbl_data, col, i))]
        if rows:
            gt = gt.tab_style(style.text(color=color), loc.body(columns=col, rows=rows))
    return gt


def cols_rank(
    gt: GT,
    *,
    exclude_rows: pl.Expr | Sequence[int | str] | Callable | int | str | bool | None = None,
    exclude_groups: str | Sequence[str] | None = None,
    bold: bool = True,
    **direction: str,
) -> GT:
    """Arrow on the header, and bold on the best cell. Chain via `.pipe(cols_rank, sel="up", off="down")`.

    Skips the bold when the best value covers over half the ranked rows, where it says nothing.
    Pass `exclude_groups` (e.g. `"baselines"`) or `exclude_rows` (Polars expression, stub names,
    indices, or callable) so baselines do not steal bold on `down`/`zero`. Set `bold=False` to
    add direction arrows without bolding (e.g. across mixed baselines).
    """
    from great_tables import loc, style

    skip = _resolve_rows(gt, exclude_rows)
    if exclude_groups is not None:
        group_col = next((c.var for c in gt._boxhead if c.type.name == "row_group"), None)
        if group_col is None:
            raise ValueError("exclude_groups requires a GT built with groupname_col")
        groups = {exclude_groups} if isinstance(exclude_groups, str) else set(exclude_groups)
        skip |= {i for i in range(len(gt._tbl_data)) if _at(gt._tbl_data, group_col, i) in groups}

    for col, d in direction.items():
        if d not in ARROW:
            raise ValueError(f"direction for {col!r} must be one of {tuple(ARROW)}, got {d!r}")
        values = list(gt._tbl_data[col])
        candidates = [(i, v) for i, v in enumerate(values) if i not in skip and not _is_missing(v)]
        gt = gt.cols_label(**{col: f"{_label(gt, col)}{ARROW[d]}"})
        if not bold or not candidates:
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
    text = HTML_LINK.sub(
        lambda m: f'[{m[3]}]({m[1]} "{m[2]}")' if m[2] else f"[{m[3]}]({m[1]})",
        str(value),
    )
    text = HTML_CODE.sub(r"`\1`", text)
    text = text.replace("|", r"\|").replace("−", "-")
    left, right = mark
    return f"{left}{text}{right}"


def _marks(gt: GT, stub: str | None) -> dict[tuple[int, str], tuple[str, str]]:
    """Bold, italic, strikethrough, and muted colour (`<sub>`) per cell. Shading is HTML-only."""
    out = {}
    for s in gt._styles:
        for cell in s.styles:
            mark = None
            if getattr(cell, "weight", None) == "bold":
                mark = ("**", "**")
            elif getattr(cell, "style", None) == "italic":
                mark = ("*", "*")
            elif getattr(cell, "decorate", None) == "line-through":
                mark = ("~~", "~~")
            elif getattr(cell, "color", None):
                mark = ("<sub>", "</sub>")  # muted HTML text maps to GFM's only subordinate text tag
            if mark and s.rownum is not None:
                out[(s.rownum, s.colname or stub)] = mark  # loc.stub() carries no column name
    return out


def _strip_marks(cell: str) -> str:
    return SUB_TAG.sub("", cell).strip("*~")


def to_markdown(gt: GT, *, group_style: str = "label") -> str:
    if group_style not in ("label", "blank", "column"):
        raise ValueError(f"group_style must be 'label', 'blank', or 'column', got {group_style!r}")
    built = gt._build_data(context="html")
    body = built._body.body
    boxhead = [c for c in gt._boxhead if c.type.name in ("default", "stub")]
    stub = next((c.var for c in gt._boxhead if c.type.name == "stub"), None)
    cols = [c.var for c in boxhead if c.var != stub]
    group = next((c.var for c in gt._boxhead if c.type.name == "row_group"), None)
    if group_style == "column" and group is None:
        raise ValueError("group_style='column' requires a GT built with groupname_col")
    spanner = {v: s.spanner_label for s in gt._spanners for v in s.vars}
    marks = _marks(gt, stub)

    notes = [(f.colname, f.footnotes[0]) for f in gt._footnotes if f.colname]
    fn_no = {col: i + 1 for i, (col, _) in enumerate(notes)}

    headers = ([_label(gt, group)] if group_style == "column" else []) + ([_text(gt._stubhead or stub)] if stub else [])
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

    col_align = {c.var: c.column_align for c in boxhead}
    grp_off = 1 if group_style == "column" else 0
    off = grp_off + (1 if stub else 0)
    rows, seen = [], None
    non_missing: list[list[str]] = [[] for _ in cols]
    for i in range(len(body)):
        grp_cell = ""
        if group and (g := _at(gt._tbl_data, group, i)) != seen:
            if group_style == "label":
                rows.append([f"**{g}**"] + [""] * len(cols))  # markdown has no row groups, so label a row
            elif seen is not None:
                rows.append([""] * (len(cols) + off))          # blank separator row between groups
            if group_style == "column":
                grp_cell = _cell(g, ("", ""))                  # Few Fig. 8.47: show group once per block
            seen = g
        out = ([grp_cell] if group_style == "column" else []) + (
            [_cell(_at(gt._tbl_data, stub, i), marks.get((i, stub), ("", "")))] if stub else []
        )
        for j, col in enumerate(cols):
            raw_v = _at(gt._tbl_data, col, i)
            missing = _is_missing(raw_v)
            v = _at(body, col, i)  # great-tables leaves unformatted cells as None (Polars) or pd.NA (Pandas)
            mark = marks.get((i, col), ("", ""))
            if missing and mark == ("<sub>", "</sub>"):
                mark = ("", "")
            cell_str = _cell(raw_v if (v is None or type(v).__name__ == "NAType") else v, mark)
            if not missing and (plain := _strip_marks(cell_str)):
                non_missing[j].append(plain)
            out.append(cell_str)
        rows.append(out)

    # align off non-missing rendered strings so pandas, polars, and sub_missing("—") behave the same
    right = [
        all(NUMERIC.fullmatch(c) for c in vals) if vals else col_align[col] == "right"
        for col, vals in zip(cols, non_missing)
    ]
    align = ["left"] * off + ["right" if r else "left" for r in right]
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
