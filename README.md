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
- `spark(values)` normalises per row before rendering, because the sparklines library wraps
  negatives in ANSI escapes and would write them into your file.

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
