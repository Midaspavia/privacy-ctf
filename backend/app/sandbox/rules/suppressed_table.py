"""A table that is hidden behind a view which suppresses rare values (the pharmacy challenge).

What the player sees: a view `view` that shows the value of `mask_column` only if at least
`min_count` rows have it (counted live on every query), otherwise '*'. The player may INSERT into
the view, at most `insert_limit` rows per run, so the threshold can be pushed over with fake rows.

What exists in the database: the raw table behind the view, and a trigger that moves the inserted
rows into it. The raw table can be read only from inside the view and the trigger. A direct read
by the player is refused by the authorizer ("no such table").
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from typing import Mapping

from ..database import insert_rows, quote_identifier as q
from ..models import Access, Tables
from .base import Rule


@dataclass(frozen=True)
class SuppressedTable(Rule):
    view: str  # the name the player knows, e.g. "pharmacy_sales"
    mask_column: str  # the column with the rare values, e.g. "product"
    raw_column_sql: Mapping[str, str] = field(default_factory=dict)  # keys, foreign keys, CHECK
    min_count: int = 3
    insert_limit: int = 4  # 0 = the view is read-only

    # -- names of the objects behind the view --

    @property
    def raw(self) -> str:
        return f"{self.view}_raw"

    @property
    def trigger(self) -> str:
        return f"{self.view}_insert"

    @property
    def inserts(self) -> tuple[str, ...]:
        return (self.view,) if self.insert_limit > 0 else ()

    # -- the Rule interface --

    def claims(self, table: str) -> bool:
        return table == self.view

    def setup(self, conn: sqlite3.Connection, tables: Tables) -> None:
        data = tables[self.view]
        names = [c["name"] for c in data["columns"]]
        if self.mask_column not in names:
            raise ValueError(f"{self.view} has no column {self.mask_column}")
        columns = ", ".join(
            f"{q(c['name'])} {c['type']} {self.raw_column_sql.get(c['name'], '')}".rstrip()
            for c in data["columns"]
        )
        conn.execute(f"CREATE TABLE {q(self.raw)} ({columns})")
        insert_rows(conn, self.raw, data)
        conn.execute(self._view_sql(names))
        if self.insert_limit > 0:
            conn.execute(self._trigger_sql(names, base_rows=len(data["rows"])))

    def allows(self, access: Access) -> bool:
        if access.is_read and access.table == self.raw:
            return access.source in (self.view, self.trigger)
        if access.is_insert and self.insert_limit > 0:
            return (access.table == self.view and access.source is None) or (
                access.table == self.raw and access.source == self.trigger
            )
        return False

    def clean_error(self, message: str) -> str:
        # e.g. "UNIQUE constraint failed: pharmacy_sales_raw.sale_id": the player knows the view
        return message.replace(self.raw, self.view)

    # -- the SQL --

    def _view_sql(self, names: list[str]) -> str:
        select = ", ".join(self._masked(n) if n == self.mask_column else f"r.{q(n)} AS {q(n)}" for n in names)
        # LIMIT -1 OFFSET 0 changes nothing in the result, but it stops SQLite from flattening the
        # view into the query of the player. A flattened view reads the raw table without telling
        # the authorizer that the view is behind it (for example in COUNT(*) or WHERE sale_id > 1),
        # and such a read looks the same as a direct read of the raw table.
        return f"CREATE VIEW {q(self.view)} AS SELECT {select} FROM {q(self.raw)} r LIMIT -1 OFFSET 0"

    def _masked(self, name: str) -> str:
        return (
            f"CASE WHEN (SELECT COUNT(*) FROM {q(self.raw)} x WHERE x.{q(name)} = r.{q(name)}) >= {self.min_count} "
            f"THEN r.{q(name)} ELSE '*' END AS {q(name)}"
        )

    def _trigger_sql(self, names: list[str], base_rows: int) -> str:
        columns = ", ".join(q(n) for n in names)
        values = ", ".join(f"NEW.{q(n)}" for n in names)
        limit = self.insert_limit
        return f"""CREATE TRIGGER {q(self.trigger)} INSTEAD OF INSERT ON {q(self.view)}
            BEGIN
              SELECT RAISE(ABORT, 'Insert limit: max. {limit} inserted rows per run')
                WHERE (SELECT COUNT(*) FROM {q(self.raw)}) >= {base_rows + limit};
              INSERT INTO {q(self.raw)} ({columns}) VALUES ({values});
            END"""
