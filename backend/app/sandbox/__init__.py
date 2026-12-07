"""SQL sandbox: runs the SQL of the player. The rules are enforced by SQLite itself.

The removed stand-in in the browser (frontend/src/app/dev-backend/sandbox.ts) looks for forbidden words in
the SQL text. That can be bypassed, because comments and quotes mean different things to the filter
and to SQLite. This package does not use the text for its decisions. It uses the authorizer of
SQLite (docs/backend-entscheide.md, section 9): while SQLite compiles a statement, it asks for every
action (read a table, insert a row, call a function) whether it is allowed.

On every run: a fresh database in memory with only the tables of the challenge, only SELECT (and
INSERT where a rule allows it), only listed functions, a time limit, a row limit, then ROLLBACK.

Usage in an endpoint (the endpoint turns SandboxError into the 400 error of API.md):

    sandbox = sandbox_for(challenge_id, tables)
    try:
        result = sandbox.run(body.sql)
    except SandboxError as e:
        raise ApiError(400, str(e))
    return QueryResponse(**result.as_dict())

The modules, each with one job:
    core.py        Sandbox: puts the steps of a run in order
    statements.py  splitting the text, first friendly check
    database.py    builds the database from the published tables
    guard.py       authorizer and time limit
    rules/         special cases of single challenges (a hidden table, keys, ...)
    presets.py     which challenge has which rules (the place for a new challenge)
    functions.py   the allowed SQL functions
    limits.py      rows, seconds, characters
    messages.py    every text the player sees
    models.py      SandboxError, QueryResult, Access, Tables
"""

from .core import Sandbox
from .functions import ALLOWED_FUNCTIONS
from .limits import Limits
from .models import QueryResult, SandboxError, Tables
from .presets import CHALLENGE_RULES, PHARMACY_RULES, sandbox_for
from .rules import ColumnConstraints, Rule, SuppressedTable
from .statements import split_statements

__all__ = [
    "ALLOWED_FUNCTIONS",
    "CHALLENGE_RULES",
    "ColumnConstraints",
    "Limits",
    "PHARMACY_RULES",
    "QueryResult",
    "Rule",
    "Sandbox",
    "SandboxError",
    "SuppressedTable",
    "Tables",
    "sandbox_for",
    "split_statements",
]
