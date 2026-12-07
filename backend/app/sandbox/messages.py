"""Every text the player can see from the sandbox, in one place."""

from __future__ import annotations

from typing import Sequence

EMPTY_QUERY = "Please enter a query."
NO_RECURSION = "“recursive” is not allowed in this challenge."
NO_ROWS = "Statement executed. It did not return any rows."


def not_allowed(inserts: Sequence[str]) -> str:
    """For everything except SELECT. `inserts` are the tables the player may insert into."""
    if not inserts:
        return "Only SELECT queries are allowed in this challenge."
    return f"Only SELECT and INSERT INTO {' or '.join(inserts)} are allowed in this challenge."


def too_long(max_length: int) -> str:
    return f"The SQL is too long (max. {max_length} characters)."


def too_many_statements(max_statements: int) -> str:
    return f"Too many statements (max. {max_statements} per run)."


def too_slow(seconds: float) -> str:
    return f"The query took too long and was stopped (limit: {seconds:g} s)."


def no_such_table(name: str | None) -> str:
    return f"no such table: {name}"


def no_such_function(name: str | None) -> str:
    return f"no such function: {name}"


def inserted(rows: int, with_result: bool) -> str:
    text = f"Inserted {rows} row(s). They are rolled back when this run ends."
    return f"{text} The table below is the result of your SELECT." if with_result else text
