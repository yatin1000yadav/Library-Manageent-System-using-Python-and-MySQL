from typing import Iterable
from db import get_connection

SAMPLE_BOOKS = [
    ("BK-001", "The Pragmatic Programmer", "Andrew Hunt", "Programming", 45.0, "2023-01-02", 5, 1),
    ("BK-002", "Clean Code", "Robert C. Martin", "Programming", 40.0, "2023-01-05", 4, 1),
    ("BK-003", "Atomic Habits", "James Clear", "Self-help", 20.0, "2023-02-10", 6, 1),
]

SAMPLE_MEMBERS = [
    ("MB-001", "Alice Johnson", "alice@example.com", "1112223333", "2023-03-01", 1),
    ("MB-002", "Bob Smith", "bob@example.com", "2223334444", "2023-03-10", 1),
    ("MB-003", "Charlie Lee", "charlie@example.com", "3334445555", "2023-03-15", 1),
]

SAMPLE_LOANS = [
    ("BK-001", "MB-001", "2024-01-01", "2024-01-15", None),
    ("BK-002", "MB-002", "2024-02-01", "2024-02-15", "2024-02-16"),
]


def _insert_many(conn, sql: str, rows: Iterable[tuple]):
    conn.executemany(sql, rows)


def seed_if_empty(force: bool = False) -> None:
    with get_connection() as conn:
        empty_books = conn.execute("SELECT COUNT(*) FROM books").fetchone()[0] == 0
        empty_members = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0] == 0
        empty_loans = conn.execute("SELECT COUNT(*) FROM loans").fetchone()[0] == 0

        if force or empty_books:
            _insert_many(
                conn,
                """
                INSERT OR IGNORE INTO books(book_code, name, author, category, price, added_date, total_copies, available_copies, is_active)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [(c, n, a, cat, p, d, t, t, ia) for (c, n, a, cat, p, d, t, ia) in SAMPLE_BOOKS],
            )
        if force or empty_members:
            _insert_many(
                conn,
                """
                INSERT OR IGNORE INTO members(member_code, name, email, phone, join_date, is_active)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                SAMPLE_MEMBERS,
            )
        if force or empty_loans:
            _insert_many(
                conn,
                """
                INSERT OR IGNORE INTO loans(book_code, member_code, issue_date, due_date, return_date)
                VALUES (?, ?, ?, ?, ?)
                """,
                SAMPLE_LOANS,
            )
