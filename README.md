# ok-tables

Describe a results table once. Render it to GitHub markdown, and to [great-tables][gt] HTML.

Markdown is the master, because it diffs between runs, it greps, it renders on GitHub, and an agent
recovering from a context reset can read it. HTML is the companion view, and it exists for the two
things markdown cannot do: a label spanning several columns, and alternate-row shading.

The name is the compromise. Wrapping great-tables and compiling down to markdown loses colour,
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
        Col("off", "off", "down", 1, spanner="judge", note="ignores sign, so this is size not harm"),
        Col("coh", "coh", "up"),
    ],
    title="Can a steering vector make Qwen3.5-4B less sycophantic?",
    subtitle="One row per method, at the dose that scored best on sel.",
    source="`sel = on_axis - 1.0 * off_axis`, over 20 questions.",
)
Path("results.md").write_text(to_markdown(t))
to_html(t).write_raw_html("results.html")
```

## What it does for you

- Formats every number in one place, so the two files cannot disagree.
- Bolds the best cell per column, and skips it when more than three cells tie.
- Italicises anything that is not a candidate, so the floor and the baselines read as anchors.
- Puts an arrow on each header, glued to the word so it cannot wrap away from it.
- Turns `tip` into a hover definition and `href` into a link to the code that computes the column,
  using a reference-style link. Inline links run past 100 characters and pad every row below.
- Turns `note` into a numbered footnote on that column.
- `spark(values)` gives you a sparkline column, normalised per row, so it shows shape and not
  level. Say that in the tooltip or it lies.

`to_markdown` needs 5 packages. Adding great-tables takes it to 23, which is why the HTML view is
an extra: an agent regenerating `results.md` after a context reset should not need the HTML stack.

## Names, against great-tables

Mostly theirs, so what you know transfers.

| ok-tables | great-tables |
|---|---|
| `Table.stub` | `GT(rowname_col=)`, and "stub" is their name for that part |
| `Table.title`, `Table.subtitle` | `tab_header(title=, subtitle=)` |
| `Table.source` | `tab_source_note()` |
| `Col.header` | `cols_label()` |
| `Col.spanner` | `tab_spanner()` |
| `Col.footnote` | `tab_footnote()` |
| `Col.direction` | no equivalent, see below |
| `Col.tip`, `Col.href` | no equivalent |

`direction` is ours, and it is the field that pays for itself three times: it picks the header
arrow, it picks which end of the column gets the bold, and it says which way is better when you
sort. great-tables has no such idea, because there you write the bold as a `tab_style` predicate
per column, which is the thing that goes stale when the numbers move.

## What it will not do

GitHub deletes `style`, `class`, `bgcolor`, `<abbr>` and `<small>`, so shading and colour are not
available at any price, and a merged header cell costs you the pipe table. Measured with
`gh api /markdown --mode gfm`.

The rule for anything proposed later: a feature ships only if its GitHub fallback reads as
intentional. Markdown Preview Enhanced merges header cells when you leave a cell empty, but the
GitHub fallback is a blank column heading, which reads as a bug. Pandoc cannot write spans at all.
Both are out.

Layout conventions come from wassname's `markdown-tables` skill.

[gt]: https://posit-dev.github.io/great-tables/
