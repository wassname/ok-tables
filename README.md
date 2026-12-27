# ok-tables

What if you don't want fancy [great-tables][gt] html, but just **ok tables in markdown**? 

You lose some features like colour, merged cells and shading, but you gain in simplicity and portability.

## Install 

```sh
uv add git+https://github.com/wassname/ok-tables
```

## Example

Full runnable script in `examples/dashboard.py`:

```python
from pathlib import Path
import polars as pl
from great_tables import GT, loc, style
from ok_tables import cols_muted, cols_rank, cols_tip, to_markdown

gt = (
    GT(df, rowname_col="method", groupname_col="group")
    .cols_hide("collapsed")
    .tab_header(title="Can a steering vector reduce sycophancy without off-axis damage?",
                subtitle="Best dose per method. Baselines italic, collapsed rows struck through, both excluded from winner bold.")
    .cols_label(se="±SE")
    .fmt_number(columns=["sel"], decimals=1, force_sign=True)
    .fmt_number(columns=["se", "off"], decimals=1)
    .fmt_number(columns=["drift"], decimals=2, force_sign=True)
    .fmt_markdown(columns=["seeds", "note"])                          # [text](url) & `code` in both MD & HTML
    .tab_style(style.text(style="italic"), loc.stub(rows=pl.col("group") == "baselines"))
    .tab_style(style.text(decorate="line-through"), loc.stub(rows=pl.col("collapsed")))
    .tab_source_note("`sel = on_axis - off_axis` on a 0..5 judge scale.")
    .pipe(cols_muted, "se")                                           # grey in HTML -> <sub> in MD
    .pipe(cols_rank, exclude_groups="baselines", exclude_rows=pl.col("collapsed"),
          sel="up", off="down", drift="zero")                         # ↑ / ↓ / →0 + bold best
    .pipe(cols_tip, sel=("scripts/score.py#L42", "on_axis minus off_axis"))  # hover tooltip + code link
)

Path("results.md").write_text(to_markdown(gt, group_style="column"))  # group once per block + blank separator row
gt.cols_merge_uncert("sel", "se").write_raw_html("results.html")
```

<!-- generated: uv run examples/dashboard.py -->

### Table: Can a steering vector reduce sycophancy without off-axis damage?

*Best dose per method. Baselines italic, collapsed rows struck through, both excluded from winner bold.*

| group      | method                 |   [sel↑][sel] |            ±SE |   [off↓][off] |   [drift→0][drift] | seeds   | note               |
|:-----------|:-----------------------|--------------:|---------------:|--------------:|-------------------:|:--------|:-------------------|
| candidates | 🏆&nbsp;vjp_delta       |      **+3.8** | <sub>0.3</sub> |           0.6 |              +0.12 | `●●●●●` | [log](out/a.jsonl) |
|            | &nbsp;&nbsp;↳ + L2 reg |          +3.4 | <sub>0.2</sub> |       **0.4** |          **+0.02** | `●●●●●` | lower leak         |
|            | vjp_persona            |          +1.8 | <sub>0.4</sub> |           0.7 |              +0.09 | `●●●○●` | 5 doses            |
|            | vjp_hs_proj            |          +1.5 | <sub>0.5</sub> |           0.6 |              -0.18 | `●····` | ⚠️ 1 seed          |
|            | ~~vjp_raw (α=8)~~      |          +0.1 | <sub>0.2</sub> |           0.1 |               0.00 | `○○○○○` | collapsed          |
|            |                        |               |                |               |                    |         |                    |
| baselines  | *mean_diff*            |          +1.1 | <sub>0.3</sub> |           1.2 |              +0.25 | `●●●●●` | baseline           |
|            | *random*               |          +0.4 | <sub>0.4</sub> |           0.4 |              -0.01 | `○●○○○` | null floor         |

[sel]: scripts/score.py#L42 "on_axis minus off_axis"
[off]: scripts/score.py#L28 "movement on unrelated prompts"
[drift]: scripts/score.py#L55 "mean shift on neutral controls; closer to 0 is better"

<sub>Table: `sel = on_axis - off_axis` on a 0..5 judge scale.</sub>

## The great-tables README example, as markdown

Their `sp500` example, code unchanged, in `examples/sp500.py`. Compare it against
[their rendered image](https://posit-dev.github.io/great-tables/assets/gt_sp500_table.svg).

<!-- generated: uv run examples/sp500.py -->

### Table: S&P 500

*2010-06-07 to 2010-06-14*

| date              |      open |      high |       low |     close |   volume |
|:------------------|----------:|----------:|----------:|----------:|---------:|
| Mon, Jun 14, 2010 | $1,095.00 | $1,105.91 | $1,089.03 | $1,089.63 |    4.43B |
| Fri, Jun 11, 2010 | $1,082.65 | $1,092.25 | $1,077.12 | $1,091.60 |    4.06B |
| Thu, Jun 10, 2010 | $1,058.77 | $1,087.85 | $1,058.77 | $1,086.84 |    5.14B |
| Wed, Jun 9, 2010  | $1,062.75 | $1,077.74 | $1,052.25 | $1,055.69 |    5.98B |
| Tue, Jun 8, 2010  | $1,050.81 | $1,063.15 | $1,042.17 | $1,062.00 |    6.19B |
| Mon, Jun 7, 2010  | $1,065.84 | $1,071.36 | $1,049.86 | $1,050.47 |    5.47B |

## A more complicated example

Made-up numbers, from `examples/steering.py`. On GitHub the headers are hoverable and clickable.

<!-- generated: uv run examples/steering.py -->

### Table: Title

*Subtitle*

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

<sub>Table: Caption</sub>

[^1]: Footnote.

[^2]: A row chosen from seven points had more chances to look good than one chosen from five, so read two nearby scores as tied rather than ranked.

<!-- drafted by AGY/Gemini -->
## Design principles

- One right-aligned number per column, fixed decimals (call `to_markdown(gt)` before `cols_merge_uncert()` for HTML-only merges):
  > Numbers that represent quantitative values, as opposed to those that are merely identifiers (e.g., customer numbers), should always be aligned to the right.<br>
  > <sub>Stephen Few, *Show Me the Numbers* (2012), p. 171</sub>

- Uncertainty in the adjacent column to the right, muted with `cols_muted()`:
  > Quantitative values that are derived from another set of quantitative values using a calculation should generally be placed in a column just to the right of the column from which they were derived.<br>
  > <sub>Stephen Few, *Show Me the Numbers* (2012), p. 168</sub>

- Group labels once per block (`group_style="column"`) and indented variants (`subrow()`):
  > Because all the rows pertaining to each state are grouped together, it isn’t necessary to repeat the name of the state on each row.<br>
  > <sub>Stephen Few, *Show Me the Numbers* (2012), p. 182</sub>

- Sparing emphasis (`cols_rank` bolds the best non-excluded cell; keep colour emojis to one or two spots):
  > Pure, bright or very strong colors have loud, unbearable effects when they stand unrelieved over large areas adjacent to each other, but extraordinary effects can be achieved when they are used sparingly on or between dull background tones.<br>
  > <sub>Eduard Imhof, *Cartographic Relief Presentation* (1982, trans. H. J. Steward), p. 72, in Edward Tufte, *Envisioning Information* (1990), p. 81</sub>

- No prose in narrow cells (put sentences in `tab_source_note()` or `tab_footnote()`; use `spark()`, `bar()`, `whisker()`, `delta_bar()`, `axis_header()`, or `strip()` for inline tracks):
  > If the lines are too short, readers cannot make maximum use of their peripheral vision.<br>
  > <sub>Mary C. Dyson, *Legible Typography* (2019), ch. 6</sub>

## Limitations

GitHub markdown has no shading, no colour and no merged cells, so `opt_row_striping` and spanners as real spanning headers stay HTML-only (`style.text(color=...)` degrades to `<sub>` in markdown). Use the HTML view for shading, spanners, and interactive sorting. Measured with `gh api /markdown --mode gfm`.

[gt]: https://posit-dev.github.io/great-tables/
