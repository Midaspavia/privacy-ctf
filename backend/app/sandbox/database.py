"""Builds the fresh in-memory database of one run from the published tables."""

from __future__ import annotations

import sqlite3
from typing import TYPE_CHECKING, Any, Mapping, Sequence

from .limits import Limits
from .models import Tables

if TYPE_CHECKING:  # only for the type hints, rules import this module
    from .rules import Rule


def quote_identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def insert_rows(conn: sqlite3.Connection, table: str, data: Mapping[str, Any]) -> None:
    marks = ",".join("?" * len(data["columns"]))
    conn.executemany(f"INSERT INTO {quote_identifier(table)} VALUES ({marks})", data["rows"])


def _create_table(conn: sqlite3.Connection, name: str, data: Mapping[str, Any], rules: Sequence[Rule]) -> None:
    columns = []
    for column in data["columns"]:
        extra = " ".join(rule.column_sql(name, column["name"]) for rule in rules).strip()
        columns.append(f"{quote_identifier(column['name'])} {column['type']} {extra}".rstrip())
    conn.execute(f"CREATE TABLE {quote_identifier(name)} ({', '.join(columns)})")
    insert_rows(conn, name, data)


def build_database(tables: Tables, rules: Sequence[Rule], limits: Limits) -> sqlite3.Connection:
    """Every published table as a plain table, unless a rule builds it (a hidden table).

    The rules run after all plain tables exist, so they can refer to them (foreign keys).
    """
    # isolation_level=None: no hidden transactions, the sandbox runs BEGIN and ROLLBACK itself.
    # cached_statements=0: a statement compiled during the setup must never be reused for the
    # player, because a reused statement would not ask the authorizer again.
    conn = sqlite3.connect(":memory:", isolation_level=None, cached_statements=0)
    conn.execute("PRAGMA foreign_keys = ON")
    for name, data in tables.items():
        if not any(rule.claims(name) for rule in rules):
            _create_table(conn, name, data, rules)
    for rule in rules:
        rule.setup(conn, tables)
    if not any(rule.inserts for rule in rules):
        conn.execute("PRAGMA query_only = ON")  # a second lock behind the authorizer
    limits.apply(conn)
    return conn
