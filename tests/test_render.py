"""A great-tables example, unchanged, must also render as markdown."""
import polars as pl
import pytest
from great_tables import GT, loc, md, style
from great_tables.data import airquality, islands

from ok_tables import (
    axis_header,
    bar,
    cols_muted,
    cols_rank,
    cols_tip,
    delta_bar,
    spark,
    strip,
    subrow,
    to_markdown,
    whisker,
)


def gt_example() -> GT:
    """From the great-tables docs, with the data source swapped to polars."""
    air = pl.from_pandas(airquality.head(5)).with_row_index("i")
    return (
        GT(air, rowname_col="i")
        .tab_header(title="New York Air Quality Measurements",
                    subtitle="Daily measurements in New York City (May 1-10, 1973)")
        .tab_spanner(label="Time", columns=["Month", "Day"])
        .tab_spanner(label="Measurement", columns=["Ozone", "Solar_R", "Wind", "Temp"])
        .fmt_number(columns=["Wind"], decimals=1)
        .tab_source_note(md("Data from the **datasets** R package."))
    )


def test_great_tables_example_renders_as_markdown():
    out = to_markdown(gt_example())
    assert "### Table: New York Air Quality Measurements" in out
    assert "*Daily measurements in New York City (May 1-10, 1973)*" in out
    assert "Time Month" in out and "Measurement Ozone" in out, "spanner becomes a prefix"
    assert "7.4" in out, "fmt_number ran, so markdown gets the formatted value"
    assert "<sub>Table: Data from the" in out, "source note is fine print, and the heading already says Table:"


def test_html_and_markdown_show_the_same_numbers():
    """One GT, two renderers, so a number in one must appear in the other."""
    gt = gt_example()
    html_body = gt.as_raw_html().split("<tbody")[1]
    out = to_markdown(gt)
    for value in ["41", "190", "7.4", "67"]:
        assert value in out and value in html_body


def test_tab_style_bold_becomes_markdown_bold():
    df = pl.DataFrame({"m": ["a", "b"], "sel": [3.8, 0.4]})
    gt = (GT(df, rowname_col="m")
          .fmt_number(columns="sel", decimals=1, force_sign=True)
          .tab_style(style.text(weight="bold"), loc.body(columns="sel", rows=[0]))
          .tab_style(style.text(style="italic"), loc.body(columns="m", rows=[1])))
    out = to_markdown(gt)
    assert "**+3.8**" in out and "*b*" in out


def test_cols_rank_adds_arrow_and_bolds_the_best():
    df = pl.DataFrame({"m": ["a", "b", "c"], "sel": [3.8, 1.0, 0.4], "coh": [1.0, 1.0, 1.0]})
    out = to_markdown(cols_rank(GT(df, rowname_col="m"), sel="up", coh="up"))
    assert "sel↑" in out and "sel ↑" not in out, "a space lets the header wrap away from the arrow"
    assert "**3.8**" in out
    assert "**1.0**" not in out, "all three rows tie on coh, so bolding says nothing"


def test_cols_tip_becomes_a_reference_link():
    df = pl.DataFrame({"m": ["a"], "sel": [3.8]})
    gt = cols_tip(cols_rank(GT(df, rowname_col="m"), sel="up"), sel=("score.py#L42", "on minus off"))
    out = to_markdown(gt)
    assert "[sel↑][sel]" in out, "arrow inside the link, so cols_tip runs after cols_rank"
    assert '[sel]: score.py#L42 "on minus off"' in out
    assert 'title="on minus off"' in gt.as_raw_html(), "the same call is a real tooltip in HTML"


def test_tab_footnote_becomes_a_marker_and_a_note():
    df = pl.DataFrame({"m": ["a"], "off": [0.6]})
    gt = GT(df, rowname_col="m").tab_footnote("Ignores sign.", locations=loc.column_labels(columns="off"))
    out = to_markdown(gt)
    assert "off[^1]" in out and "[^1]: Ignores sign." in out


def test_spark_is_row_normalised():
    assert spark([-2.0, 0.0, 5.0]) == "▁▃█"
    assert len(spark([1.0, 1.0, 1.0])) == 3


def test_no_stub_and_a_pandas_frame():
    """great-tables takes pandas and needs no stub column, so neither can we."""
    out = to_markdown(GT(islands.head(3)))
    assert out.count("|") > 0


@pytest.mark.parametrize("module", ["examples.sp500", "examples.steering", "examples.dashboard"])
def test_readme_examples_are_current(module):
    """README tables are generated, so they must match what the examples print now."""
    from importlib import import_module
    from pathlib import Path

    mod = import_module(module)
    readme = (Path(__file__).parents[1] / "README.md").read_text()
    assert to_markdown(mod.table(), **getattr(mod, "MD_KWARGS", {})).strip() in readme


def test_row_groups_become_a_label_row():
    """markdown has no row groups, so groupname_col must not vanish silently."""
    df = pl.DataFrame({"grp": ["a", "a", "b"], "m": ["x", "y", "z"], "v": [1.0, 2.0, 3.0]})
    out = to_markdown(GT(df, rowname_col="m", groupname_col="grp"))
    assert "| **a**" in out and "| **b**" in out
    assert out.index("**a**") < out.index("| x") < out.index("**b**")


def test_stubhead_label_and_hidden_columns():
    df = pl.DataFrame({"m": ["x"], "v": [1.0], "secret": ["s"]})
    out = to_markdown(GT(df, rowname_col="m").tab_stubhead(label="method").cols_hide("secret"))
    assert "| method" in out and "secret" not in out and "| s " not in out


def test_no_stub_means_no_empty_first_column():
    out = to_markdown(GT(pl.DataFrame({"v": [1.0]})))
    assert out.splitlines()[0].count("|") == 2, "one column, so two pipes and no empty stub cell"


def test_pipe_is_escaped_and_minus_is_ascii():
    """A raw pipe ends the column, and great-tables' unicode minus does not match a grep for -."""
    df = pl.DataFrame({"raw": ["a|b"], "v": [-2.5]})
    out = to_markdown(GT(df).fmt_percent("v", decimals=0))
    assert r"a\|b" in out
    assert "-250%" in out and "−" not in out


def test_percent_and_integer_formats_carry_over():
    df = pl.DataFrame({"v": [0.15], "n": [1000]})
    out = to_markdown(GT(df).fmt_percent("v", decimals=0).fmt_integer("n"))
    assert "15%" in out and "1,000" in out


def test_bar_is_the_markdown_answer_to_gt_plt_bar():
    assert bar(1.0) == "█" * 10
    assert bar(0.0) == ""
    assert len(bar(0.62)) == 7


def test_merged_columns_survive_and_a_spanner_repeats_its_label():
    """cols_merge is applied by great-tables. A spanner cannot span, so it repeats per column."""
    df = pl.DataFrame({"m": ["x"], "v": [1.5], "e": [0.1], "lo": [1.0], "hi": [2.0]})
    out = to_markdown(GT(df, rowname_col="m")
                      .fmt_number(["v", "e", "lo", "hi"], decimals=1)
                      .cols_merge_uncert("v", "e")
                      .cols_merge_range("lo", "hi")
                      .tab_spanner(label="fit", columns=["v", "lo"]))
    assert "1.5 ± 0.1" in out and "1.0–2.0" in out
    assert "fit v" in out and "fit lo" in out
    assert "| e " not in out and "| hi " not in out, "merged sources are hidden"


def test_cols_rank_zero_and_exclude_rows():
    df = pl.DataFrame({"m": ["a", "b", "null"], "off": [0.6, 0.7, 0.0], "drift": [0.50, 0.01, -0.40]})
    out = to_markdown(cols_rank(GT(df, rowname_col="m"), exclude_rows=[2], off="down", drift="zero"))
    assert "drift→0" in out
    assert "**0.01**" in out and "**0.5**" not in out, "zero picks closest to 0, not max"
    assert "**0.6**" in out and "**0.0**" not in out, "excluded baseline does not steal bold on down"


def test_muted_color_becomes_sub_and_keeps_right_alignment():
    df = pl.DataFrame({"m": ["a", "b"], "score": [0.81, 0.64], "se": [0.04, 0.05]})
    gt = (GT(df, rowname_col="m")
          .fmt_number(["score", "se"], decimals=2)
          .tab_style(style.text(color="#666"), loc.body(columns="se")))
    out = to_markdown(gt)
    assert "<sub>0.04</sub>" in out and "<sub>0.05</sub>" in out
    sep = out.splitlines()[1]
    assert sep.endswith(":|"), "sub-wrapped numbers still right-align"


def test_group_style_blank_and_subrow():
    df = pl.DataFrame({"grp": ["cand", "cand", "base"], "m": ["a", subrow("+ L2"), "rand"], "v": [1.0, 0.9, 0.1]})
    out = to_markdown(GT(df, rowname_col="m", groupname_col="grp"), group_style="blank")
    assert "&nbsp;&nbsp;↳ + L2" in out
    assert "**cand**" not in out and "**base**" not in out
    assert any(line.replace("|", "").strip() == "" for line in out.splitlines())


def test_whisker_shared_scale_and_zero_line():
    w_hi = whisker(0.82, 0.74, 0.90, domain=(-0.1, 1.0), width=19)
    w_zero = whisker(0.08, -0.04, 0.20, domain=(-0.1, 1.0), width=19)
    assert w_hi.startswith("`") and w_hi.endswith("`") and len(w_hi) == 21
    assert "┆" in w_hi and "●" in w_hi and "├" in w_hi and "┤" in w_hi
    assert w_hi.index("●") > w_zero.index("●")


def test_cols_rank_pipe_polars_expr_and_exclude_groups():
    df = pl.DataFrame({
        "grp": ["models", "models", "baselines"],
        "m": ["a", "b", "null"],
        "off": [0.6, 0.7, 0.0],
        "is_base": [False, False, True],
    })
    out_group = to_markdown(
        GT(df, rowname_col="m", groupname_col="grp")
        .cols_hide("is_base")
        .pipe(cols_rank, exclude_groups="baselines", off="down"),
        group_style="blank",
    )
    out_expr = to_markdown(
        GT(df, rowname_col="m", groupname_col="grp")
        .cols_hide("is_base")
        .pipe(cols_rank, exclude_rows=pl.col("is_base"), off="down"),
        group_style="blank",
    )
    out_name = to_markdown(
        GT(df, rowname_col="m", groupname_col="grp")
        .cols_hide("is_base")
        .pipe(cols_rank, exclude_rows=["null"], off="down"),
        group_style="blank",
    )
    for out in (out_group, out_expr, out_name):
        assert "**0.6**" in out and "**0.0**" not in out

    with pytest.raises(ValueError, match="groupname_col"):
        GT(df.drop("grp"), rowname_col="m").pipe(cols_rank, exclude_groups="baselines", off="down")


def test_cols_rank_callable_works_on_polars_and_pandas():
    import pandas as pd

    data = {"m": ["a", "b", "null"], "off": [0.6, 0.7, 0.0]}
    for frame in (pd.DataFrame(data), pl.DataFrame(data)):
        out = to_markdown(
            GT(frame, rowname_col="m").pipe(cols_rank, exclude_rows=lambda d: d["m"] == "null", off="down")
        )
        assert "**0.6**" in out and "**0.0**" not in out


def test_cols_rank_handles_nan_and_arrows_only():
    df = pl.DataFrame({"m": ["a", "b", "c"], "x": [float("nan"), 1.0, 2.0]})
    out = to_markdown(GT(df, rowname_col="m").pipe(cols_rank, x="up"))
    assert "**2.0**" in out

    out_no_bold = to_markdown(GT(df, rowname_col="m").pipe(cols_rank, bold=False, x="up"))
    assert "x↑" in out_no_bold and "**2.0**" not in out_no_bold


def test_cols_muted_and_sub_missing_preserve_alignment():
    df = pl.DataFrame({
        "m": ["a", "b"],
        "score": [0.81, None],
        "se": [0.04, None],
        "all_null": pl.Series([None, None], dtype=pl.Float64),
    })
    gt = (
        GT(df, rowname_col="m")
        .fmt_number(["score", "se", "all_null"], decimals=2)
        .sub_missing(missing_text="—")
        .pipe(cols_muted, ["se", "all_null"])
    )
    out = to_markdown(gt)
    assert "<sub>0.04</sub>" in out
    assert "<sub>—</sub>" not in out
    # All three numeric columns stay right-aligned even with missing placeholders
    sep_cells = [c.strip() for c in out.splitlines()[1].strip("|").split("|")]
    assert sep_cells[0].startswith(":") and not sep_cells[0].endswith(":")
    assert all(c.endswith(":") for c in sep_cells[1:])


def test_to_markdown_never_wraps_missing_cell_in_sub():
    df = pl.DataFrame({"m": ["a", "b"], "se": [0.04, None]})
    gt = (
        GT(df, rowname_col="m")
        .fmt_number("se", decimals=2)
        .sub_missing(missing_text="—")
        .tab_style(style.text(color="#666666"), loc.body(columns="se"))
    )
    out = to_markdown(gt)
    assert "<sub>0.04</sub>" in out and "<sub>—</sub>" not in out
    assert out.splitlines()[1].endswith(":|")


def test_strikethrough_on_stub_and_numeric_cells():
    df = pl.DataFrame({"m": ["good", "mid", "collapsed"], "sel": [3.8, 1.5, 0.02], "coh": [0.99, 0.95, 0.21]})
    gt = (
        GT(df, rowname_col="m")
        .fmt_number(["sel", "coh"], decimals=2)
        .tab_style(style.text(decorate="line-through"), loc.stub(rows=pl.col("coh") < 0.80))
        .tab_style(style.text(decorate="line-through"), loc.body(columns="coh", rows=pl.col("coh") < 0.80))
        .pipe(cols_rank, exclude_rows=pl.col("coh") < 0.80, sel="up")
    )
    out = to_markdown(gt)
    assert "~~collapsed~~" in out
    assert "~~0.21~~" in out
    assert "**3.80**" in out
    sep_cells = [c.strip() for c in out.splitlines()[1].strip("|").split("|")]
    assert sep_cells[1].endswith(":") and sep_cells[2].endswith(":"), "struck numeric cells stay right-aligned"


def test_fmt_markdown_links_and_code_unwrap_cleanly():
    df = pl.DataFrame({
        "m": ["[a](a.py#L1)"],
        "shift": [delta_bar(0.3, 0.45, half=5)],
        "note": ['best ([jsonl](out/a.jsonl "raw"))'],
    })
    gt = GT(df, rowname_col="m").fmt_markdown(columns=["m", "shift", "note"])
    out = to_markdown(gt)
    assert "[a](a.py#L1)" in out
    assert '[jsonl](out/a.jsonl "raw")' in out
    assert "`·····┆███··`" in out
    assert "<a " not in out and "<code>" not in out
    html_out = gt.as_raw_html()
    assert '<a href="out/a.jsonl" title="raw">jsonl</a>' in html_out
    assert "<code>·····┆███··</code>" in html_out


def test_group_style_column_shows_group_once_per_block():
    df = pl.DataFrame({
        "scope": ["Boundary", "Boundary", "Bulk"],
        "recipe": ["TCW", "CMT", "SPP"],
        "docs": [330.0, 258.0, 2700.0],
    })
    gt = (
        GT(df, rowname_col="recipe", groupname_col="scope")
        .tab_stubhead(label="Recipe")
        .cols_label(scope="Scope")
        .fmt_number("docs", decimals=1)
    )
    out = to_markdown(gt, group_style="column")
    lines = out.splitlines()
    assert lines[0].startswith("| Scope")
    assert out.count("Boundary") == 1 and out.count("Bulk") == 1
    assert any(line.replace("|", "").strip() == "" for line in lines), "blank separator between blocks"
    assert "2,700.0" in out
    assert lines[1].endswith(":|")

    with pytest.raises(ValueError, match="groupname_col"):
        to_markdown(GT(df.drop("scope"), rowname_col="recipe"), group_style="column")


def test_delta_bar_axis_header_and_strip_align():
    hdr = axis_header((-0.45, 0.45), width=15)
    pos = delta_bar(0.42, 0.45, half=7)
    neg = delta_bar(-0.35, 0.45, half=7)
    assert len(hdr) == len(pos) == len(neg) == 17  # 15 inner chars + 2 backticks
    assert pos.index("┆") == neg.index("┆") and hdr[pos.index("┆")] == "0"
    assert "\u00a0" in hdr

    w_hdr = axis_header((-1, 5), width=19)
    w_track = whisker(3.8, 3.2, 4.4, (-1, 5), width=19)
    assert len(w_hdr) == len(w_track) == 21
    assert w_hdr[w_track.index("┆")] == "0"

    assert strip([True, True, False, None]) == "`●●○·`"
