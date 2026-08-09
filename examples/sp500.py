"""The great-tables README example, unchanged, rendered as markdown instead.

Run it to regenerate the README block: `uv run examples/sp500.py`
"""
from great_tables import GT
from great_tables.data import sp500

from ok_tables import to_markdown

start_date = "2010-06-07"
end_date = "2010-06-14"


def table() -> GT:
    sp500_mini = sp500[(sp500["date"] >= start_date) & (sp500["date"] <= end_date)]
    return (
        GT(sp500_mini)
        .tab_header(title="S&P 500", subtitle=f"{start_date} to {end_date}")
        .fmt_currency(columns=["open", "high", "low", "close"])
        .fmt_date(columns="date", date_style="wd_m_day_year")
        .fmt_number(columns="volume", compact=True)
        .cols_hide(columns="adj_close")
    )


if __name__ == "__main__":
    print(to_markdown(table()))
