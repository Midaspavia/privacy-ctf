"""Looking at the SQL text: splitting it into statements and a first, friendly check.

Nothing here decides what is allowed. The authorizer (guard.py) does that, and SQLite itself tells
it what a statement does. This module only splits the text and refuses the usual mistakes early.
"""

from __future__ import annotations

import sqlite3

# A statement may start with one of these words (plus INSERT where a rule allows it).
# EXPLAIN is not on the list, because the authorizer cannot see it.
READ_STATEMENTS = frozenset({"select", "with", "values"})


def split_statements(sql: str) -> list[str]:
    """Splits at the semicolons that end a statement.

    SQLite decides what is complete (sqlite3.complete_statement), so semicolons inside strings,
    quoted names and comments do not split.
    """
    statements, start = [], 0
    for i, char in enumerate(sql):
        if char == ";" and sqlite3.complete_statement(sql[start : i + 1]):
            statements.append(sql[start : i + 1])
            start = i + 1
    if sql[start:].strip():
        statements.append(sql[start:])
    return statements


def _code_start(statement: str) -> int:
    """Index of the first character that is not whitespace and not part of a leading comment."""
    i, n = 0, len(statement)
    while i < n:
        if statement[i].isspace():
            i += 1
        elif statement.startswith("--", i):
            j = statement.find("\n", i)
            i = n if j == -1 else j + 1
        elif statement.startswith("/*", i):
            j = statement.find("*/", i + 2)
            i = n if j == -1 else j + 2
        else:
            break
    return i


def is_blank(statement: str) -> bool:
    """Only whitespace, comments or a lone semicolon."""
    i = _code_start(statement)
    return i >= len(statement) or statement[i] == ";"


def first_word(statement: str) -> str:
    """The first keyword of the statement in lower case, after leading whitespace and comments."""
    i = _code_start(statement)
    j = i
    while j < len(statement) and (statement[j].isalnum() or statement[j] == "_"):
        j += 1
    return statement[i:j].lower()
