import sqlite3
import time
from contextlib import contextmanager
from typing import Dict, List

SCHEMA = """
CREATE TABLE IF NOT EXISTS books (
    book_code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    author TEXT,
    category TEXT,
    price REAL DEFAULT 0,
    added_date TEXT,
    total_copies INTEGER DEFAULT 1,
    available_copies INTEGER DEFAULT 1,
    is_active INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS members (
    member_code TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    join_date TEXT,
    is_active INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS loans (
    loan_id INTEGER PRIMARY KEY AUTOINCREMENT,
    book_code TEXT NOT NULL,
    member_code TEXT NOT NULL,
    issue_date TEXT NOT NULL,
    due_date TEXT NOT NULL,
    return_date TEXT,
    FOREIGN KEY(book_code) REFERENCES books(book_code),
    FOREIGN KEY(member_code) REFERENCES members(member_code)
);

CREATE INDEX IF NOT EXISTS idx_loans_active ON loans(return_date);
CREATE INDEX IF NOT EXISTS idx_loans_due ON loans(due_date);
"""

EXPECTED_COLUMNS: Dict[str, List[str]] = {
    "books": [
        "book_code",
        "name",
        "author",
        "category",
        "price",
        "added_date",
        "total_copies",
        "available_copies",
        "is_active",
    ],
    "members": [
        "member_code",
        "name",
        "email",
        "phone",
        "join_date",
        "is_active",
    ],
    "loans": [
        "loan_id",
        "book_code",
        "member_code",
        "issue_date",
        "due_date",
        "return_date",
    ],
}


def _table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()
    return row is not None


def _get_columns(conn: sqlite3.Connection, table: str) -> List[str]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    return [r[1] for r in rows]


def _recreate_table(conn: sqlite3.Connection, table: str) -> None:
    # Rename old table if exists
    if _table_exists(conn, table):
        backup_name = f"{table}__backup_{int(time.time())}"
        conn.execute(f"ALTER TABLE {table} RENAME TO {backup_name}")
        # Try to migrate common columns where possible
    # Create fresh schema
    conn.executescript(SCHEMA)


def _ensure_table(conn: sqlite3.Connection, table: str) -> None:
    if not _table_exists(conn, table):
        conn.executescript(SCHEMA)
        return
    actual = _get_columns(conn, table)
    expected = EXPECTED_COLUMNS[table]
    if set(actual) != set(expected):
        # Backup and recreate, then attempt best-effort migration of overlapping columns
        backup_name = f"{table}__backup_{int(time.time())}"
        conn.execute(f"ALTER TABLE {table} RENAME TO {backup_name}")
        conn.executescript(SCHEMA)
        overlap = [c for c in expected if c in actual and c != "loan_id"]
        if overlap:
            cols = ",".join(overlap)
            try:
                conn.execute(f"INSERT INTO {table}({cols}) SELECT {cols} FROM {backup_name}")
            except Exception:
                # Ignore if incompatible types or missing columns
                pass


def initialize_database(db_path: str = "library.db") -> None:
    conn = sqlite3.connect(db_path, check_same_thread=False)
    try:
        # Ensure all tables exist with expected columns
        for t in ("books", "members", "loans"):
            _ensure_table(conn, t)
        conn.commit()
    finally:
        conn.close()


@contextmanager
def get_connection(db_path: str = "library.db"):
    conn = sqlite3.connect(db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.commit()
        conn.close()


def query_df(conn: sqlite3.Connection, sql: str, params: tuple = ()):  # lazy import pandas
    import pandas as pd

    cur = conn.execute(sql, params)
    rows = cur.fetchall()
    if not rows:
        # Return an empty DataFrame with columns derived from query where possible
        cols = [c[0] for c in cur.description] if cur.description else []
        return pd.DataFrame(columns=cols)
    cols = [c[0] for c in cur.description]
    return pd.DataFrame(rows, columns=cols)
