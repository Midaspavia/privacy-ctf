"""The base class of a rule. A rule is a special case of one challenge.

The sandbox itself knows nothing about a single challenge: it only lets the player read the
published tables. Everything special is a Rule that is handed to Sandbox(tables, rules=[...]).

To write a new kind of rule, subclass Rule and override only what you need. Every method has a
default that does nothing, so a rule can be as small as one method:

    class TwoDecimals(Rule):               # example: another rule that only adds a function
        functions = frozenset({"printf"})

See suppressed_table.py for a larger one and presets.py for how rules are attached to a challenge.
"""

from __future__ import annotations

import sqlite3

from ..models import Access, Tables


class Rule:
    # Tables the player may INSERT INTO. A challenge without such a table is read-only.
    inserts: tuple[str, ...] = ()
    # Extra SQL functions for this challenge, on top of functions.ALLOWED_FUNCTIONS.
    functions: frozenset[str] = frozenset()

    def claims(self, table: str) -> bool:
        """True if this rule builds the table itself (see setup) instead of the plain table."""
        return False

    def column_sql(self, table: str, column: str) -> str:
        """Extra SQL after the type of a column of a plain table, e.g. "PRIMARY KEY"."""
        return ""

    def setup(self, conn: sqlite3.Connection, tables: Tables) -> None:
        """Creates special objects (tables, views, triggers). Runs before the authorizer is on."""

    def allows(self, access: Access) -> bool:
        """True to allow an action that the basic policy would refuse. Cannot forbid anything."""
        return False

    def clean_error(self, message: str) -> str:
        """Rewrites an error text of SQLite, e.g. to hide the name of an internal table."""
        return message
