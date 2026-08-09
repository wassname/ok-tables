import re

import polars as pl
import pytest

from ok_tables import Col, Table, spark, to_html, to_markdown

df = pl.DataFrame({
    "method": ["vjp_delta", "mean_diff", "random"],
    "sel": [3.8, 1.1, 0.4],
    "off": [0.6, 1.2, 0.4],
    "coh": [1.0, 1.0, 1.0],
    "role": ["candidate", "baseline", "floor"],
})
t = Table(
    df=df, stub="method",
    cols=[Col("sel", "sel", "up", 1, True, "judge", "score.py#L42", "on minus off"),
          Col("off", "off", "down", 1, False, "judge", footnote="ignores sign"),
          Col("coh", "coh", "up", 2)],
    title="Does it work?", subtitle="One row per method.", source="sel = on - off.",
)


def numbers(text: str) -> list[str]:
    return re.findall(r"[-+]?\d+\.\d+", re.sub(r"<[^>]+>|\*\*|\*", "", text))


def test_markdown_and_html_agree():
    """The two renderers read one dataframe, so they must show the same numbers in the same order."""
    md = to_markdown(t)
    body = md.split("|", 1)[1].split("<sub>")[0]
    assert numbers(body) == numbers(to_html(t).as_raw_html().split("<tbody")[1])


def test_bold_best_and_italic_non_candidates():
    md = to_markdown(t)
    assert "**+3.8**" in md and "*mean_diff*" in md and "*random*" in md
    assert "**1.00**" not in md, "all three rows tie on coh, so bolding it says nothing"


def test_tooltip_is_a_reference_link():
    md = to_markdown(t)
    assert "[judge sel↑][sel]" in md
    assert '[sel]: score.py#L42 "on minus off"' in md
    assert "judge sel ↑" not in md, "a space before the arrow lets the header wrap"


def test_footnote_numbering():
    md = to_markdown(t)
    assert "[judge off↓][^1]" not in md, "off has no href, so no reference link"
    assert "judge off↓[^1]" in md
    assert "[^1]: ignores sign" in md


def test_spark_is_row_normalised_and_ascii_safe():
    s = spark([-2.0, 0.0, 5.0])
    assert "\x1b" not in s, "no ANSI: we map the blocks ourselves"
    assert len(s) == 3


@pytest.mark.parametrize("bad", [[1.0, 1.0, 1.0]])
def test_spark_flat(bad):
    assert len(spark(bad)) == 3


def test_readme_example_is_current():
    """The README table is generated, so it must match what examples/steering.py prints now."""
    from pathlib import Path

    from examples.steering import t as example

    readme = Path(__file__).parents[1] / "README.md"
    assert to_markdown(example).strip() in readme.read_text()
