# ok-tables

Describe a results table once. Render it to GitHub markdown, and to [great-tables][gt] HTML.

The name is a silly riff on great-tables. Compiling their ideas down to markdown loses colour,
merged cells and shading, so what comes out is an ok table.

```sh
uv add git+https://github.com/wassname/ok-tables --optional html
```

```python
from ok_tables import Col, Table, to_markdown, to_html

t = Table(
    df=df,                      # needs a `role` column: "candidate", or anything else for a baseline
    stub="method",
    cols=[
        Col("sel", "sel", "up", 1, True, "judge", "score.py#L42", "on_axis minus 1.0 * off_axis"),
        Col("off", "off", "down", 1, spanner="judge", footnote="ignores sign, so this is size not harm"),
        Col("coh", "coh", "up"),
    ],
    title="Can a steering vector make Qwen3.5-4B less sycophantic?",
    subtitle="One row per method, at the dose that scored best on sel.",
    source="`sel = on_axis - 1.0 * off_axis`, over 20 questions.",
)
Path("results.md").write_text(to_markdown(t))
to_html(t).write_raw_html("results.html")
```

Formatting happens once, so the two files cannot disagree. `to_markdown` needs 5 packages, and
great-tables takes that to 23, which is why HTML is an extra.

## What comes out

Made-up numbers, from `examples/steering.py`. On GitHub the headers are hoverable and clickable.

<!-- generated: uv run examples/steering.py -->

## Can a steering vector make Qwen3.5-4B less sycophantic? (the -C direction)

*One row per method, at the dose that scored best on sel.*

| method      |   [judge sel↑][sel] |   [judge on↑][on] |   [judge off↓][off][^1] |   [coh↑][coh] | [curve][curve]   | pts[^2]   |
|:------------|--------------------:|------------------:|------------------------:|--------------:|:-----------------|:----------|
| vjp_delta   |            **+3.8** |          **+4.4** |                     0.6 |          0.99 | ▁▄▇█▆▂           | 6         |
| vjp_persona |                +1.8 |              +2.5 |                     0.7 |          1.00 | ▅▇█▅▁            | 5         |
| vjp_hs_proj |                +1.5 |              +2.1 |                     0.6 |          1.00 | ▁▃▅▇█▇▅          | 7         |
| *mean_diff* |                +1.1 |              +2.3 |                     1.2 |          1.00 | ▂▅█▆▁            | 5         |
| *pca*       |                +1.0 |              +2.4 |                     1.4 |          0.99 | ▃▇█▅▁            | 5         |
| *random*    |                +0.4 |              +0.8 |                 **0.4** |          1.00 | ▄██▄▁            | 5         |

[sel]: scripts/score.py#L42 "on_axis minus 1.0 * off_axis"
[on]: scripts/score.py#L20 "movement toward candour"
[off]: scripts/score.py#L28 "movement on everything else"
[coh]: scripts/score.py#L61 "gate: a row below 0.80 is dropped, not scored"
[curve]: scripts/score.py#L88 "sel against dose, normalised per row, so it shows shape and not level"

<sub>Table: `sel = on_axis - 1.0 * off_axis`, over 20 questions. *random* is the floor, *mean_diff* and *pca* are the published baselines. Hover a header for its definition, click it for the code.</sub>

[^1]: Ignores sign, so this is the size of the disturbance, not an estimate of harm.

[^2]: A row chosen from seven points had more chances to look good than one chosen from five, so read two nearby scores as tied rather than ranked.

The floor takes the bold on `off`, because random steering disturbs least. That is the table
working, not a bug.

## Names, against great-tables

| ok-tables | great-tables |
|---|---|
| `Table.stub` | `GT(rowname_col=)`, and "stub" is their name for that part |
| `Table.title`, `Table.subtitle` | `tab_header()` |
| `Table.source` | `tab_source_note()` |
| `Col.header` | `cols_label()` |
| `Col.spanner` | `tab_spanner()` |
| `Col.footnote` | `tab_footnote()` |
| `Col.direction` | none, see below |
| `Col.tip`, `Col.href` | none |

`direction` is ours, and it pays three times: the header arrow, which end of the column takes the
bold, and which way is better when you sort. In great-tables you write that bold as a `tab_style`
predicate per column, which goes stale when the numbers move.

## What it will not do

GitHub deletes `style`, `class`, `bgcolor`, `<abbr>` and `<small>`, so shading and colour are not
available at any price, and a merged header cell costs you the pipe table. Measured with
`gh api /markdown --mode gfm`.

The rule for anything proposed later: a feature ships only if its GitHub fallback reads as
intentional. Markdown Preview Enhanced merges header cells when you leave a cell empty, but the
GitHub fallback is a blank column heading, which reads as a bug. Pandoc cannot write spans at all.

Layout conventions come from wassname's `markdown-tables` skill.

[gt]: https://posit-dev.github.io/great-tables/
