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
from great_tables import GT, loc, md, style
from ok_tables import axis_header, cols_muted, cols_rank, cols_tip, to_markdown

gt = (
    GT(df, rowname_col="method", groupname_col="group")
    .cols_hide("collapsed")
    .tab_header(title="Can a steering vector reduce sycophancy without off-axis damage?",
                subtitle="Best dose per method. Baselines italic, collapsed rows struck through, both excluded from winner bold.")
    .cols_label(se="±SE", ci=md(axis_header((-1.0, 5.0), width=19)))  # aligns 0 directly over ┆
    .fmt_number(columns=["sel"], decimals=1, force_sign=True)
    .fmt_number(columns=["se", "off"], decimals=1)
    .fmt_number(columns=["drift"], decimals=2, force_sign=True)
    .fmt_markdown(columns=["ci", "seeds", "note"])                    # [text](url) & `code` in both MD & HTML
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

| group      | method                 |   [sel↑][sel] |            ±SE | `-1 0             +5`   |   [off↓][off] |   [drift→0][drift] | seeds   | note               |
|:-----------|:-----------------------|--------------:|---------------:|:------------------------|--------------:|-------------------:|:--------|:-------------------|
| candidates | 🏆&nbsp;vjp_delta       |      **+3.8** | <sub>0.3</sub> | `···┆·········├●─┤··`   |           0.6 |              +0.12 | `●●●●●` | [log](out/a.jsonl) |
|            | &nbsp;&nbsp;↳ + L2 reg |          +3.4 | <sub>0.2</sub> | `···┆········├●┤····`   |       **0.4** |          **+0.02** | `●●●●●` | lower leak         |
|            | vjp_persona            |          +1.8 | <sub>0.4</sub> | `···┆··├─●──┤·······`   |           0.7 |              +0.09 | `●●●○●` | 5 doses            |
|            | vjp_hs_proj            |          +1.5 | <sub>0.5</sub> | `···┆├───●─┤········`   |           0.6 |              -0.18 | `●····` | ⚠️ 1 seed          |
|            | ~~vjp_raw (α=8)~~      |          +0.1 | <sub>0.2</sub> | `··├●┤··············`   |           0.1 |               0.00 | `○○○○○` | collapsed          |
|            |                        |               |                |                         |               |                    |         |                    |
| baselines  | *mean_diff*            |          +1.1 | <sub>0.3</sub> | `···┆├─●─┤··········`   |           1.2 |              +0.25 | `●●●●●` | baseline           |
|            | *random*               |          +0.4 | <sub>0.4</sub> | `··├─●──┤···········`   |           0.4 |              -0.01 | `○●○○○` | null floor         |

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

## Why one number per column?

Tables exist to let your eyes scan one comparable number straight down a column:

- **One number per numeric cell** (Stephen Few, *Show Me the Numbers*, ch. 8, pp. 168–174, 184; A.S.C. Ehrenberg, *"Rudiments of Numeracy"*, 1977; Edward Tufte, *VDQI*, pp. 171–172; Jon Schwabish, *"Ten Guidelines for Better Tables"*, 2020). Right-aligning decimal places only works when each cell holds a single number. Packing `a / b`, `a ± b`, `a (b%)`, or `a [c, d]` into one cell shifts the main value sideways whenever the second number changes width, breaks browser sorting, and breaks `ok-tables`' numeric right-alignment.
- **Put uncertainty and bounds in adjacent columns to the right** — e.g. `score↑ | ±SE` or `tab_spanner("score (95% CI)", ["est", "lo", "hi"])`, removing repeated units or brackets from every row (Schwabish #7; Simon Fear's `booktabs` convention). Mute `±SE` / `lo` / `hi` with `.pipe(cols_muted, "se")` (grey in HTML, `<sub>` in Markdown, automatically skipping nulls), so italic stays reserved for baseline/control rows.
- **Need merged cells in HTML only?** Call `to_markdown(gt)` *before* `cols_merge_uncert()` / `cols_merge_range()` so Markdown keeps clean separate right-aligned columns while HTML gets merged cells that still sort numerically:

  ```python
  Path("results.md").write_text(to_markdown(gt))                         # separate score↑ | ±SE
  gt.cols_merge_uncert("score", "SE").write_raw_html("results.html")     # merged in HTML, still sortable
  ```

- **Stretch Markdown without breaking alignment:** use `whisker()` or `delta_bar()` with `axis_header()` (aligning `0` directly over `┆`), `strip()` for per-seed pass/fail dots, `subrow("+ L2")` for indented ablation rows, `to_markdown(gt, group_style="column" | "blank")` for block grouping, `style.text(decorate="line-through")` for disqualified rows, and `.pipe(cols_rank, exclude_groups="baselines", drift="zero")` (or `exclude_rows=pl.col(...)` on a `.cols_hide()` column) so baselines do not steal bold on `down`/`zero` columns.
- **Keep prose out of cells.** Use `tab_source_note()` and `tab_footnote()` (or bullets below the table) for sentences, and keep any trailing `notes` column to short ≤4-word tags and links.

## Limitations

GitHub markdown has no shading, no colour and no merged cells, so `opt_row_striping` and spanners as real spanning headers stay HTML-only (`style.text(color=...)` degrades to `<sub>` in markdown). Use the HTML view for shading, spanners, and interactive sorting. Measured with `gh api /markdown --mode gfm`.

[gt]: https://posit-dev.github.io/great-tables/
