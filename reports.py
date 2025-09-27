import datetime as dt
import pandas as pd
import altair as alt

from db import query_df


def build_dashboard_metrics(conn) -> dict:
    today = dt.date.today().isoformat()
    metrics = {
        "total_books": conn.execute("SELECT COUNT(*) FROM books").fetchone()[0],
        "total_members": conn.execute("SELECT COUNT(*) FROM members").fetchone()[0],
        "active_loans": conn.execute("SELECT COUNT(*) FROM loans WHERE return_date IS NULL").fetchone()[0],
        "overdue_loans": conn.execute(
            "SELECT COUNT(*) FROM loans WHERE return_date IS NULL AND due_date < ?",
            (today,),
        ).fetchone()[0],
    }

    metrics["top_books_df"] = query_df(
        conn,
        """
        SELECT b.name AS book, COUNT(*) AS borrows
        FROM loans l
        JOIN books b ON b.book_code = l.book_code
        GROUP BY l.book_code
        ORDER BY borrows DESC
        LIMIT 10
        """,
    )

    metrics["loans_by_month_df"] = query_df(
        conn,
        """
        SELECT substr(issue_date, 1, 7) AS month, COUNT(*) AS num
        FROM loans
        GROUP BY month
        ORDER BY month
        """,
    )

    return metrics


def build_charts(metrics: dict) -> dict:
    charts = {}

    tb = metrics.get("top_books_df")
    if tb is None or tb.empty:
        tb = pd.DataFrame({"book": ["No data"], "borrows": [0]})
    charts["top_books"] = (
        alt.Chart(tb)
        .mark_bar()
        .encode(
            x=alt.X("borrows:Q", title="Borrows"),
            y=alt.Y("book:N", sort="-x", title="Book"),
        )
        .properties(height=320)
    )

    lm = metrics.get("loans_by_month_df")
    if lm is None or lm.empty:
        lm = pd.DataFrame({"month": [], "num": []})
    charts["loans_by_month"] = (
        alt.Chart(lm)
        .mark_line(point=True)
        .encode(
            x=alt.X("month:N", title="Month"),
            y=alt.Y("num:Q", title="Loans"),
        )
        .properties(height=320)
    )

    return charts
