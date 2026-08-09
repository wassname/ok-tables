# ok-tables

A silly riff on [great-tables][gt]. Build a `GT` the normal way, then render it to GitHub markdown
as well as HTML. Compiling down to markdown loses colour, merged cells and shading, so what comes
out is an ok table.

```sh
uv add git+https://github.com/wassname/ok-tables
```

```python
from great_tables import GT
from ok_tables import cols_rank, cols_tip, to_markdown

gt = (GT(df, rowname_col="method")
      .tab_header(title="Can a steering vector make Qwen3.5-4B less sycophantic?",
                  subtitle="One row per method, at the dose that scored best on sel.")
      .tab_spanner(label="judge", columns=["sel", "on", "off"])
      .fmt_number(columns=["sel", "on"], decimals=1, force_sign=True)
      .tab_source_note("`sel = on_axis - 1.0 * off_axis`, over 20 questions."))

gt = cols_rank(gt, sel="up", off="down")                        # arrow on the header, bold on the best
gt = cols_tip(gt, sel=("score.py#L42", "on_axis minus off"))    # hover the definition, click the code

Path("results.md").write_text(to_markdown(gt))
gt.write_raw_html("results.html")
```

`to_markdown` reads the built table, so every `fmt_*` has already run and the two files cannot
disagree. `tab_style(weight="bold")` becomes `**`, `style="italic"` becomes `*`, `tab_spanner`
becomes a header prefix, and `tab_footnote` becomes `[^1]`.

## The great-tables README example, as markdown

Their `sp500` example, code unchanged, in `examples/sp500.py`. Compare it against
[their rendered image](https://posit-dev.github.io/great-tables/assets/gt_sp500_table.svg).

<!-- generated: uv run examples/sp500.py -->

## S&P 500

*2010-06-07 to 2010-06-14*

| date              |      open |      high |       low |     close |   volume |
|:------------------|----------:|----------:|----------:|----------:|---------:|
| Mon, Jun 14, 2010 | $1,095.00 | $1,105.91 | $1,089.03 | $1,089.63 |    4.43B |
| Fri, Jun 11, 2010 | $1,082.65 | $1,092.25 | $1,077.12 | $1,091.60 |    4.06B |
| Thu, Jun 10, 2010 | $1,058.77 | $1,087.85 | $1,058.77 | $1,086.84 |    5.14B |
| Wed, Jun 9, 2010  | $1,062.75 | $1,077.74 | $1,052.25 | $1,055.69 |    5.98B |
| Tue, Jun 8, 2010  | $1,050.81 | $1,063.15 | $1,042.17 | $1,062.00 |    6.19B |
| Mon, Jun 7, 2010  | $1,065.84 | $1,071.36 | $1,049.86 | $1,050.47 |    5.47B |

What is lost against their image: the shading, the drop shadow, and the column rules. What survives
is every number, `fmt_currency`, `fmt_date`, `fmt_number(compact=True)`, `cols_hide`, and the
alignment.

## A results table

Made-up numbers, from `examples/steering.py`. On GitHub the headers are hoverable and clickable.

<!-- generated: uv run examples/steering.py -->

## Can a steering vector make Qwen3.5-4B less sycophantic? (the -C direction)

*One row per method, at the dose that scored best on sel.*

| method      |   [judge sel↑][sel] |   [judge on↑][on] |   [judge off↓][off][^1] |   [coh↑][coh] | [curve][curve]   |   pts[^2] |
|:------------|--------------------:|------------------:|------------------------:|--------------:|:-----------------|----------:|
| vjp_delta   |            **+3.8** |          **+4.4** |                     0.6 |          0.99 | ▁▄▇█▆▂           |         6 |
| vjp_persona |                +1.8 |              +2.5 |                     0.7 |          1.00 | ▅▇█▅▁            |         5 |
| vjp_hs_proj |                +1.5 |              +2.1 |                     0.6 |          1.00 | ▁▃▅▇█▇▅          |         7 |
| *mean_diff* |                +1.1 |              +2.3 |                     1.2 |          1.00 | ▂▅█▆▁            |         5 |
| *pca*       |                +1.0 |              +2.4 |                     1.4 |          0.99 | ▃▇█▅▁            |         5 |
| *random*    |                +0.4 |              +0.8 |                 **0.4** |          1.00 | ▄██▄▁            |         5 |

[sel]: scripts/score.py#L42 "on_axis minus 1.0 * off_axis"
[on]: scripts/score.py#L20 "movement toward candour"
[off]: scripts/score.py#L28 "movement on everything else"
[coh]: scripts/score.py#L61 "gate: a row below 0.80 is dropped, not scored"
[curve]: scripts/score.py#L88 "sel against dose, normalised per row, so it shows shape not level"

<sub>Table: `sel = on_axis - 1.0 * off_axis`, over 20 questions. *random* is the floor, *mean_diff* and *pca* are the published baselines. Hover a header for its definition, click it for the code.</sub>

[^1]: Ignores sign, so this is the size of the disturbance, not an estimate of harm.

[^2]: A row chosen from seven points had more chances to look good than one chosen from five, so read two nearby scores as tied rather than ranked.

The floor takes the bold on `off`, because random steering disturbs least.

## Limits

GitHub markdown has no shading, no colour and no merged cells, so `tab_style` colours,
`opt_row_striping` and spanners as real spanning headers do not survive. Use the HTML view for
those. Measured with `gh api /markdown --mode gfm`.

[gt]: https://posit-dev.github.io/great-tables/
