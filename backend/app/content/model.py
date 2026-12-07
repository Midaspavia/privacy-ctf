"""What a storyline and a challenge consist of. Only data, no logic.

The texts are the same for every player. What differs per player (the tables and the hashed
answers) is part of the dataset (source/datasets/, source/answers.json).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, get_args

from ..normalize import Kind
from ..shop.models import Shop

# How hard a challenge is, from easy to hard. The start page shows it next to every challenge.
Difficulty = Literal["Easy", "Medium", "Hard"]
DIFFICULTIES: tuple[str, ...] = get_args(Difficulty)  # ("Easy", "Medium", "Hard"), in this order

# The rules text of a plain challenge, in which the sandbox only allows reading.
READ_ONLY = ("Only SELECT queries are allowed.",)


@dataclass(frozen=True)
class Fact:
    label: str
    value: str
    # True if the player found the value in an earlier challenge: shown with a "Notebook" label
    notebook: bool = False


@dataclass(frozen=True)
class Finale:
    """Shown after the last challenge of a storyline."""

    headline: str
    summary: str
    lesson: str


@dataclass(frozen=True)
class Challenge:
    id: str
    title: str
    difficulty: Difficulty
    tables: tuple[str, ...]  # the published tables in this challenge's sandbox
    story: str
    facts: tuple[Fact, ...]
    task: str
    answer_label: str
    placeholder: str
    starter_sql: str
    # How the answer is normalized before it is hashed (app/normalize.py):
    # "count" (7, seven), "id" (T-1234, 1234) or "text" (a keyword). The prefix is only for "id".
    answer_kind: Kind
    hints: tuple[str, ...]  # hint 1 after 3 wrong answers, hint 2 after 5 (game/rules.py)
    # shown once the challenge is solved. Values between ** are highlighted (highlights.py).
    note: str
    why: str
    prevent_title: str
    prevent_text: str
    answer_prefix: str = ""
    # what the SQL sandbox allows, as text for the player (the sandbox itself: app/sandbox/presets.py)
    rules: tuple[str, ...] = READ_ONLY
    # extra text per column in the schema panel, "table.column" -> note
    column_notes: dict[str, str] = field(default_factory=dict)
    # a webshop in the challenge (app/shop/, docs/shop-entscheide.md), None for most challenges
    shop: Shop | None = None


@dataclass(frozen=True)
class Storyline:
    """Its difficulty is not set here: the game shows the range of its challenges ("Easy → Hard")."""

    id: str
    title: str
    blurb: str
    challenges: tuple[Challenge, ...]  # in the order the player solves them
    finale: Finale
