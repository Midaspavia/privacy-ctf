"""The limits of one run, as one object. Change a number here or pass another Limits to Sandbox."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass


@dataclass(frozen=True)
class Limits:
    row_limit: int = 500  # rows in a result, the rest is cut off
    time_limit: float = 2.0  # seconds per run, then the query is stopped
    max_sql_length: int = 5000  # characters, as in schemas.SqlText
    max_statements: int = 10  # statements per run
    max_value_length: int = 1_000_000  # bytes of one string or blob inside SQLite

    def apply(self, conn: sqlite3.Connection) -> None:
        """Sets the limits of SQLite itself (against huge strings and deeply nested queries).

        Needs Python 3.11 or newer, older versions skip it. The authorizer and the time limit
        work on every version.
        """
        if not hasattr(conn, "setlimit"):
            return
        for name, value in (
            ("SQLITE_LIMIT_LENGTH", self.max_value_length),
            ("SQLITE_LIMIT_SQL_LENGTH", self.max_sql_length),
            ("SQLITE_LIMIT_EXPR_DEPTH", 100),
            ("SQLITE_LIMIT_COMPOUND_SELECT", 20),
            ("SQLITE_LIMIT_FUNCTION_ARG", 16),
            ("SQLITE_LIMIT_LIKE_PATTERN_LENGTH", 1000),
            ("SQLITE_LIMIT_ATTACHED", 0),
        ):
            constant = getattr(sqlite3, name, None)
            if constant is not None:
                conn.setlimit(constant, value)
