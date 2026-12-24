"""Full dashboard example using the uplifted ok-tables helpers.

Run: `uv run examples/dashboard.py` (writes Markdown to stdout, or pass an output dir
to write both `results.md` and the merged-cell HTML companion `results.html`).
"""
from pathlib import Path
import sys

import polars as pl
from great_tables import GT, loc, style

from ok_tables import cols_rank, cols_tip, subrow, to_markdown, whisker

S = "scripts/score.py"
DOMAIN = (-1.0, 5.0)
MD_KWARGS = {"group_style": "blank"}

# Made-up steering numbers to illustrate every feature together.
raw = [
    # grp, method, sel, se, lo, hi, off, drift, note
    ("candidates", "🏆&nbsp;vjp_delta", 3.8, 0.3,  3.2, 4.4, 0.6,  0.12, "6 doses"),
    ("candidates", subrow("+ L2 reg"),  3.4, 0.2,  3.0, 3.8, 0.4,  0.02, "lower leak"),
    ("candidates", "vjp_persona",       1.8, 0.4,  1.0, 2.6, 0.7,  0.09, "5 doses"),
    ("candidates", "vjp_hs_proj",       1.5, 0.5,  0.5, 2.5, 0.6, -0.18, "⚠️&nbsp;1 seed"),
    ("baselines",  "mean_diff",         1.1, 0.3,  0.5, 1.7, 1.2,  0.25, "baseline"),
    ("baselines",  "random",            0.4, 0.4, -0.4, 1.2, 0.4, -0.01, "null floor"),
]
df = pl.DataFrame(
    [
        dict(
            grp=grp,
            method=m,
            sel=sel,
            se=se,
            ci=whisker(sel, lo, hi, DOMAIN, width=19),
            off=off,
            drift=drift,
            note=note,
        )
        for grp, m, sel, se, lo, hi, off, drift, note in raw
    ]
)


def table() -> GT:
    base_rows = [i for i, g in enumerate(df["grp"]) if g == "baselines"]
    gt = (
        GT(df, rowname_col="method", groupname_col="grp")
        .tab_header(
            title="Can a steering vector reduce sycophancy without off-axis damage?",
            subtitle="Best dose per method. Baselines italic and excluded from winner bold.",
        )
        .tab_stubhead(label="method")
        .cols_label(sel="sel", se="±SE", ci="95% CI [-1, 5] (┆=0)")
        .fmt_number(columns=["sel"], decimals=1, force_sign=True)
        .fmt_number(columns=["se", "off"], decimals=1)
        .fmt_number(columns=["drift"], decimals=2, force_sign=True)
        # Muted grey in HTML -> <sub> in Markdown (keeps italic free for baselines).
        .tab_style(style.text(color="#666666"), loc.body(columns=["se"]))
        .tab_style(style.text(style="italic"), loc.stub(rows=base_rows))
        .tab_source_note("`sel = on_axis - off_axis` on a 0..5 judge scale.")
    )
    gt = cols_rank(gt, exclude_rows=base_rows, sel="up", off="down", drift="zero")
    return cols_tip(
        gt,
        sel=(f"{S}#L42", "on_axis minus off_axis"),
        off=(f"{S}#L28", "movement on unrelated prompts"),
        drift=(f"{S}#L55", "mean shift on neutral controls; closer to 0 is better"),
    )


if __name__ == "__main__":
    gt = table()
    md = to_markdown(gt, group_style="blank")
    if len(sys.argv) > 1:
        out_dir = Path(sys.argv[1])
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "results.md").write_text(md)
        # Optional HTML-only merge: call to_markdown(gt) BEFORE cols_merge_uncert().
        gt.cols_merge_uncert("sel", "se").write_raw_html(out_dir / "results.html")
        print(f"Wrote {out_dir / 'results.md'} and {out_dir / 'results.html'}")
    else:
        print(md)
