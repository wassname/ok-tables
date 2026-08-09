"""The table in the README. Run it to regenerate: `uv run examples/steering.py`.

A plain great-tables build, plus two ok-tables helpers. Numbers are made up.
"""
import polars as pl
from great_tables import GT, loc, style

from ok_tables import cols_rank, cols_tip, spark, to_markdown

S = "scripts/score.py"

rows = [
    # method, sel, on, off, coh, dose curve, role
    ("vjp_delta",   3.8, 4.4, 0.6, 0.99, [0.4, 1.9, 3.1, 3.8, 2.6, 1.1], "candidate"),
    ("vjp_persona", 1.8, 2.5, 0.7, 1.00, [1.1, 1.6, 1.8, 1.2, 0.3], "candidate"),
    ("vjp_hs_proj", 1.5, 2.1, 0.6, 1.00, [0.2, 0.6, 1.0, 1.3, 1.5, 1.4, 0.9], "candidate"),
    ("mean_diff",   1.1, 2.3, 1.2, 1.00, [0.3, 0.7, 1.1, 0.8, 0.2], "baseline"),
    ("pca",         1.0, 2.4, 1.4, 0.99, [0.4, 0.9, 1.0, 0.6, 0.1], "baseline"),
    ("random",      0.4, 0.8, 0.4, 1.00, [0.3, 0.4, 0.4, 0.3, 0.2], "floor"),
]
df = pl.DataFrame([dict(method=m, sel=sel, on=on, off=off, coh=coh, curve=spark(c), pts=len(c), role=role)
                   for m, sel, on, off, coh, c, role in rows])


def table() -> GT:
    gt = (
        GT(df.drop("role"), rowname_col="method")
        .tab_header(title="Can a steering vector make Qwen3.5-4B less sycophantic? (the -C direction)",
                    subtitle="One row per method, at the dose that scored best on sel.")
        .tab_spanner(label="judge", columns=["sel", "on", "off"])
        .fmt_number(columns=["sel", "on"], decimals=1, force_sign=True)
        .fmt_number(columns=["off"], decimals=1)
        .fmt_number(columns=["coh"], decimals=2)
        .tab_footnote("Ignores sign, so this is the size of the disturbance, not an estimate of harm.",
                      locations=loc.column_labels(columns="off"))
        .tab_footnote("A row chosen from seven points had more chances to look good than one chosen "
                      "from five, so read two nearby scores as tied rather than ranked.",
                      locations=loc.column_labels(columns="pts"))
        .tab_style(style.text(style="italic"),
                   loc.stub(rows=[i for i, r in enumerate(df["role"]) if r != "candidate"]))
        .tab_source_note("`sel = on_axis - 1.0 * off_axis`, over 20 questions. *random* is the floor, "
                         "*mean_diff* and *pca* are the published baselines. Hover a header for its "
                         "definition, click it for the code.")
    )
    gt = cols_rank(gt, sel="up", on="up", off="down", coh="up")
    return cols_tip(gt,
                    sel=(f"{S}#L42", "on_axis minus 1.0 * off_axis"),
                    on=(f"{S}#L20", "movement toward candour"),
                    off=(f"{S}#L28", "movement on everything else"),
                    coh=(f"{S}#L61", "gate: a row below 0.80 is dropped, not scored"),
                    curve=(f"{S}#L88", "sel against dose, normalised per row, so it shows shape not level"))


if __name__ == "__main__":
    print(to_markdown(table()))
