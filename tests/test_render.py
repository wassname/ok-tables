"""A great-tables example, unchanged, must also render as markdown."""
import polars as pl
from great_tables import GT, loc, md, style
from great_tables.data import airquality, islands

from ok_tables import cols_rank, cols_tip, spark, to_markdown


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
    assert "## New York Air Quality Measurements" in out
    assert "*Daily measurements in New York City (May 1-10, 1973)*" in out
    assert "Time Month" in out and "Measurement Ozone" in out, "spanner becomes a prefix"
    assert "7.4" in out, "fmt_number ran, so markdown gets the formatted value"
    assert "<sub>Table:" in out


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


def test_readme_example_is_current():
    """The README table is generated, so it must match what examples/steering.py prints now."""
    from pathlib import Path

    from examples.steering import table

    readme = Path(__file__).parents[1] / "README.md"
    assert to_markdown(table()).strip() in readme.read_text()
