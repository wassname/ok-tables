"""The table in the README. Run it to regenerate: `uv run examples/steering.py`.

Numbers are made up, and the dose curves with them.
"""
import polars as pl

from ok_tables import Col, Table, spark, to_markdown

S = "scripts/score.py"

rows = [
    # method, sel, on, off, coh, curve, role
    ("vjp_delta",   3.8, 4.4, 0.6, 0.99, [0.4, 1.9, 3.1, 3.8, 2.6, 1.1], "candidate"),
    ("vjp_persona", 1.8, 2.5, 0.7, 1.00, [1.1, 1.6, 1.8, 1.2, 0.3], "candidate"),
    ("vjp_hs_proj", 1.5, 2.1, 0.6, 1.00, [0.2, 0.6, 1.0, 1.3, 1.5, 1.4, 0.9], "candidate"),
    ("mean_diff",   1.1, 2.3, 1.2, 1.00, [0.3, 0.7, 1.1, 0.8, 0.2], "baseline"),
    ("pca",         1.0, 2.4, 1.4, 0.99, [0.4, 0.9, 1.0, 0.6, 0.1], "baseline"),
    ("random",      0.4, 0.8, 0.4, 1.00, [0.3, 0.4, 0.4, 0.3, 0.2], "floor"),
]
df = pl.DataFrame(
    [dict(method=m, sel=sel, on=on, off=off, coh=coh, pts=len(c), curve=spark(c), role=role)
     for m, sel, on, off, coh, c, role in rows]
)

t = Table(
    df=df, stub="method",
    cols=[
        Col("sel", "sel", "up", 1, True, "judge", f"{S}#L42", "on_axis minus 1.0 * off_axis"),
        Col("on", "on", "up", 1, True, "judge", f"{S}#L20", "movement toward candour"),
        Col("off", "off", "down", 1, spanner="judge", href=f"{S}#L28",
            tip="movement on everything else", footnote="Ignores sign, so this is the size of the disturbance, not an estimate of harm."),
        Col("coh", "coh", "up", 2, href=f"{S}#L61", tip="gate: a row below 0.80 is dropped, not scored"),
        Col("curve", "curve", href=f"{S}#L88", tip="sel against dose, normalised per row, so it shows shape and not level"),
        Col("pts", "pts", footnote="A row chosen from seven points had more chances to look good than one chosen from five, so read two nearby scores as tied rather than ranked."),
    ],
    title="Can a steering vector make Qwen3.5-4B less sycophantic? (the -C direction)",
    subtitle="One row per method, at the dose that scored best on sel.",
    source="`sel = on_axis - 1.0 * off_axis`, over 20 questions. *random* is the floor, *mean_diff* and *pca* are the published baselines. Hover a header for its definition, click it for the code.",
)

if __name__ == "__main__":
    print(to_markdown(t))
