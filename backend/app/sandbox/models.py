"""Small data carriers that all modules of the sandbox share. No logic here."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from typing import Any, Mapping

# The published tables of a challenge, in the format of source/datasets/example.json
# (key "tables"):  {"squad": {"columns": [{"name": "player_id", "type": "INTEGER"}], "rows": [[1]]}}
Tables = Mapping[str, Mapping[str, Any]]


class SandboxError(Exception):
    """An error the player should see (not permitted, SQL error, too slow). Text for the frontend."""


@dataclass
class QueryResult:
    columns: list[str]
    rows: list[list[Any]]
    truncated: bool = False
    message: str | None = None
    sql: str = ""  # the statement that returned this result
    # one entry per statement that returned rows; columns/rows above are the last of them
    results: list[QueryResult] = field(default_factory=list)

    def as_dict(self) -> dict:
        """The fields of QueryResponse in schemas.py (camelCase)."""
        return {
            "columns": self.columns,
            "rows": self.rows,
            "rowCount": len(self.rows),
            "truncated": self.truncated,
            "message": self.message,
            "results": [
                {
                    "sql": r.sql,
                    "columns": r.columns,
                    "rows": r.rows,
                    "rowCount": len(r.rows),
                    "truncated": r.truncated,
                }
                for r in self.results
            ],
        }


@dataclass(frozen=True)
class Access:
    """One question of SQLite to the authorizer: "may this statement do this?".

    SQLite names the table itself, so comments, quotes and spelling in the SQL text do not matter.
    `source` is the name of the view or trigger that causes the access, and None when the SQL
    that the player typed accesses it directly. That is how a hidden table can be readable from
    inside its view but not from the player's own SQL.
    """

    action: int  # sqlite3.SQLITE_READ, SQLITE_INSERT, SQLITE_FUNCTION, ...
    arg1: str | None
    arg2: str | None
    dbname: str | None
    source: str | None

    @property
    def table(self) -> str | None:
        """The table for SQLITE_READ and SQLITE_INSERT."""
        return self.arg1

    @property
    def function(self) -> str | None:
        """The name of the function for SQLITE_FUNCTION."""
        return self.arg2

    @property
    def is_read(self) -> bool:
        return self.action == sqlite3.SQLITE_READ

    @property
    def is_insert(self) -> bool:
        return self.action == sqlite3.SQLITE_INSERT
