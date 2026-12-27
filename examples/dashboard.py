"""Full dashboard example using the uplifted ok-tables helpers.

Run: `uv run examples/dashboard.py` (writes Markdown to stdout, or pass an output dir
to write both `results.md` and the merged-cell HTML companion `results.html`).
"""
from pathlib import Path
import sys

import polars as pl
from great_tables import GT, loc, md, style

from ok_tables import (
    axis_header,
    cols_muted,
    cols_rank,
    cols_tip,
    strip,
    subrow,
    to_markdown,
    whisker,
)

S = "scripts/score.py"
DOMAIN = (-1.0, 5.0)
MD_KWARGS = {"group_style": "column"}

# Made-up steering numbers to illustrate every feature together.
raw = [
    # group, method, sel, se, lo, hi, off, drift, seeds, collapsed, note
    ("candidates", "🏆&nbsp;vjp_delta", 3.8, 0.3,  3.2, 4.4, 0.6,  0.12, [True] * 5,                          False, "[log](out/a.jsonl)"),
    ("candidates", subrow("+ L2 reg"),  3.4, 0.2,  3.0, 3.8, 0.4,  0.02, [True] * 5,                          False, "lower leak"),
    ("candidates", "vjp_persona",       1.8, 0.4,  1.0, 2.6, 0.7,  0.09, [True, True, True, False, True],     False, "5 doses"),
    ("candidates", "vjp_hs_proj",       1.5, 0.5,  0.5, 2.5, 0.6, -0.18, [True, None, None, None, None],      False, "⚠️&nbsp;1 seed"),
    ("candidates", "vjp_raw (α=8)",     0.1, 0.2, -0.3, 0.5, 0.1,  0.00, [False] * 5,                         True,  "collapsed"),
    ("baselines",  "mean_diff",         1.1, 0.3,  0.5, 1.7, 1.2,  0.25, [True] * 5,                          False, "baseline"),
    ("baselines",  "random",            0.4, 0.4, -0.4, 1.2, 0.4, -0.01, [False, True, False, False, False],  False, "null floor"),
]
df = pl.DataFrame(
    [
        dict(
            group=grp,
            method=m,
            sel=sel,
            se=se,
            ci=whisker(sel, lo, hi, DOMAIN, width=19),
            off=off,
            drift=drift,
            seeds=strip(s),
            collapsed=collapsed,
            note=note,
        )
        for grp, m, sel, se, lo, hi, off, drift, s, collapsed, note in raw
    ]
)


def table() -> GT:
    return (
        GT(df, rowname_col="method", groupname_col="group")
        .cols_hide("collapsed")
        .tab_header(
            title="Can a steering vector reduce sycophancy without off-axis damage?",
            subtitle="Best dose per method. Baselines italic, collapsed rows struck through, both excluded from winner bold.",
        )
        .tab_stubhead(label="method")
        .cols_label(sel="sel", se="±SE", ci=md(axis_header(DOMAIN, width=19)))
        .fmt_number(columns=["sel"], decimals=1, force_sign=True)
        .fmt_number(columns=["se", "off"], decimals=1)
        .fmt_number(columns=["drift"], decimals=2, force_sign=True)
        .fmt_markdown(columns=["ci", "seeds", "note"])
        .tab_style(style.text(style="italic"), loc.stub(rows=pl.col("group") == "baselines"))
        .tab_style(style.text(decorate="line-through"), loc.stub(rows=pl.col("collapsed")))
        .tab_source_note("`sel = on_axis - off_axis` on a 0..5 judge scale.")
        .pipe(cols_muted, "se")
        .pipe(
            cols_rank,
            exclude_groups="baselines",
            exclude_rows=pl.col("collapsed"),
            sel="up",
            off="down",
            drift="zero",
        )
        .pipe(
            cols_tip,
            sel=(f"{S}#L42", "on_axis minus off_axis"),
            off=(f"{S}#L28", "movement on unrelated prompts"),
            drift=(f"{S}#L55", "mean shift on neutral controls; closer to 0 is better"),
        )
    )


if __name__ == "__main__":
    gt = table()
    md_out = to_markdown(gt, **MD_KWARGS)
    if len(sys.argv) > 1:
        out_dir = Path(sys.argv[1])
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "results.md").write_text(md_out)
        # Optional HTML-only merge: call to_markdown(gt) BEFORE cols_merge_uncert().
        gt.cols_merge_uncert("sel", "se").write_raw_html(out_dir / "results.html")
        print(f"Wrote {out_dir / 'results.md'} and {out_dir / 'results.html'}")
    else:
        print(md_out)
