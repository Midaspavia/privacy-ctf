"""The authorizer and the time limit of one run.

While SQLite compiles a statement, it asks `authorize` for every single action. The answer comes
from two places, in this order:
  1. the rules of the challenge (rules/), which can allow something extra, for example reading a
     hidden table from inside its view,
  2. the basic policy below: reading the published tables, calling the listed functions, and
     nothing else.
"""

from __future__ import annotations

import sqlite3
import time
from typing import Sequence

from . import messages
from .models import Access
from .rules import Rule


class Guard:
    def __init__(
        self,
        *,
        tables: frozenset[str],
        functions: frozenset[str],
        rules: Sequence[Rule],
        inserts: Sequence[str],
        time_limit: float,
    ):
        self.tables = tables
        self.functions = functions
        self.rules = rules
        self.not_allowed = messages.not_allowed(inserts)
        self.time_limit = time_limit
        self.active = True  # switched off at the end, so the clean-up is not checked
        self.denied: str | None = None  # the first reason why something was refused
        self.timed_out = False
        self.deadline = 0.0

    def start(self) -> None:
        self.deadline = time.monotonic() + self.time_limit

    def stop(self) -> None:
        self.active = False

    # -- the authorizer (set with Connection.set_authorizer) --

    def authorize(self, action, arg1, arg2, dbname, source) -> int:
        if not self.active:
            return sqlite3.SQLITE_OK
        access = Access(action, arg1, arg2, dbname, source)
        if any(rule.allows(access) for rule in self.rules):
            return sqlite3.SQLITE_OK
        refusal = self._refusal(access)
        if refusal is None:
            return sqlite3.SQLITE_OK
        if self.denied is None:
            self.denied = refusal
        return sqlite3.SQLITE_DENY

    def _refusal(self, access: Access) -> str | None:
        """The basic policy. None means allowed, a text means refused with this message."""
        if access.action == sqlite3.SQLITE_SELECT:
            return None
        if access.is_read:
            # sqlite_master, pragma_...(), hidden tables and the tables of other challenges
            return None if access.table in self.tables else messages.no_such_table(access.table)
        if access.action == sqlite3.SQLITE_FUNCTION:
            if (access.function or "").lower() in self.functions:
                return None
            return messages.no_such_function(access.function)
        if access.action == sqlite3.SQLITE_RECURSIVE:
            return messages.NO_RECURSION
        # INSERT, UPDATE, DELETE, CREATE, DROP, ALTER, ATTACH, PRAGMA, BEGIN/COMMIT/ROLLBACK, ...
        return self.not_allowed

    # -- the time limit (set with Connection.set_progress_handler) --

    def progress(self) -> int:
        """Called every few VM steps. A non-zero return interrupts the statement."""
        if self.active and time.monotonic() > self.deadline:
            self.timed_out = True
            return 1
        return 0
