"""Sandbox: runs the SQL of the player. This module only puts the other modules in order.

    text check  ->  fresh database  ->  authorizer and time limit  ->  run  ->  rollback

    statements.py  splits the text and refuses the usual mistakes early
    database.py    builds the database from the published tables
    guard.py       the authorizer and the time limit (SQLite decides, not the text)
    rules/         the special cases of single challenges
    limits.py      rows, seconds, characters
    messages.py    every text the player sees
"""

from __future__ import annotations

import sqlite3
from typing import Any, Iterable, Sequence

from . import messages
from .database import build_database
from .functions import ALLOWED_FUNCTIONS
from .guard import Guard
from .limits import Limits
from .models import QueryResult, SandboxError, Tables
from .rules import Rule
from .statements import READ_STATEMENTS, first_word, is_blank, split_statements


class Sandbox:
    def __init__(
        self,
        tables: Tables,
        rules: Sequence[Rule] = (),
        *,
        limits: Limits = Limits(),
        extra_functions: Iterable[str] = (),
    ):
        self.tables = tables
        self.rules = tuple(rules)
        self.limits = limits
        self.functions = frozenset(
            ALLOWED_FUNCTIONS
            | {f.lower() for f in extra_functions}
            | {f.lower() for rule in self.rules for f in rule.functions}
        )
        self.inserts = tuple(name for rule in self.rules for name in rule.inserts)
        self.first_words = READ_STATEMENTS | ({"insert"} if self.inserts else frozenset())

    def run(self, sql: str) -> QueryResult:
        """Runs the SQL of the player. Raises SandboxError. Everything is rolled back afterwards."""
        statements = self._check_text(sql)
        conn = build_database(self.tables, self.rules, self.limits)
        guard = Guard(
            tables=frozenset(self.tables),
            functions=self.functions,
            rules=self.rules,
            inserts=self.inserts,
            time_limit=self.limits.time_limit,
        )
        try:
            return self._execute(conn, guard, statements)
        except sqlite3.Error as e:
            raise SandboxError(self._explain(e, guard)) from None
        finally:
            self._discard(conn, guard)

    # -- the steps of a run --

    def _check_text(self, sql: str) -> list[str]:
        if len(sql) > self.limits.max_sql_length:
            raise SandboxError(messages.too_long(self.limits.max_sql_length))
        statements = [s for s in split_statements(sql) if not is_blank(s)]
        if not statements:
            raise SandboxError(messages.EMPTY_QUERY)
        if len(statements) > self.limits.max_statements:
            raise SandboxError(messages.too_many_statements(self.limits.max_statements))
        # A friendly message for the usual mistakes. The authorizer is the real check.
        for statement in statements:
            if first_word(statement) not in self.first_words:
                raise SandboxError(messages.not_allowed(self.inserts))
        return statements

    def _execute(self, conn: sqlite3.Connection, guard: Guard, statements: list[str]) -> QueryResult:
        results: list[QueryResult] = []
        conn.execute("BEGIN")
        changes_before = conn.total_changes
        conn.set_authorizer(guard.authorize)
        conn.set_progress_handler(guard.progress, 1000)
        guard.start()
        for statement in statements:
            cursor = conn.execute(statement)
            if cursor.description is not None:  # every statement with a result is shown
                fetched = cursor.fetchmany(self.limits.row_limit + 1)
                results.append(
                    QueryResult(
                        columns=[d[0] for d in cursor.description],
                        rows=[[_plain(v) for v in row] for row in fetched[: self.limits.row_limit]],
                        truncated=len(fetched) > self.limits.row_limit,
                        sql=statement.strip(),
                    )
                )
            cursor.close()
        last = results[-1] if results else QueryResult(columns=[], rows=[])
        result = QueryResult(last.columns, last.rows, last.truncated, results=results)
        inserted = conn.total_changes - changes_before
        if inserted > 0:
            result.message = messages.inserted(inserted, with_result=bool(result.columns))
        elif not result.columns:
            result.message = messages.NO_ROWS
        return result

    def _explain(self, error: sqlite3.Error, guard: Guard) -> str:
        """The text for the player: the reason of the authorizer, the time limit or SQLite's own."""
        if guard.denied:
            return guard.denied
        if guard.timed_out:
            return messages.too_slow(self.limits.time_limit)
        message = str(error)
        for rule in self.rules:
            message = rule.clean_error(message)
        return message

    @staticmethod
    def _discard(conn: sqlite3.Connection, guard: Guard) -> None:
        guard.stop()
        try:
            conn.execute("ROLLBACK")
        except sqlite3.Error:
            pass  # no transaction left
        conn.close()


def _plain(value: Any) -> Any:
    return "<blob>" if isinstance(value, (bytes, bytearray)) else value
