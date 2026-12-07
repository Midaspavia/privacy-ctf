"""Reads content.db (schema.sql, made by tools/build_content.py). The game reads nothing else.

What is plain in content.db can be read at any time: storylines, challenge titles, the published
tables. The rest only opens with a key from game.db (docs/backend-entscheide.md, sections 21 and 25):

    db = ContentDB(path)
    info = db.find("injury-2")
    db.open_content(info, keys.get(info.previous_id))   # story, facts, hints ... (key of injury-1)
    key = db.key_for(info, "t 1234")                     # None if the answer is wrong
    db.open_solution(info, key)                          # note, why, prevent, finale

The file is read once at the start and opened read-only, the game never writes to it.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from ..hashing import find_match
from ..normalize import Kind, candidates
from ..sandbox import Tables
from ..sealing import derive_key, open_sealed
from ..shop.models import Shop
from .model import Fact, Finale

SCHEMA_VERSION = "2"  # written by tools/build_content.py, raise it when schema.sql changes


class ContentError(Exception):
    """content.db is missing, outdated or broken. A problem of the installation, not of the player."""


@dataclass(frozen=True)
class StorylineInfo:
    """Plain: shown on the start page before anything is solved."""

    id: str
    title: str
    blurb: str
    challenge_ids: tuple[str, ...]  # in the order the player solves them


@dataclass(frozen=True)
class ChallengeInfo:
    """Plain: what the game needs to know about a challenge before it is opened."""

    id: str
    storyline_id: str
    position: int  # 0 = first of its storyline
    title: str
    difficulty: str  # Easy, Medium or Hard
    answer_kind: Kind
    answer_prefix: str
    tables: tuple[str, ...]
    previous_id: str | None  # None for the first challenge of a storyline
    next_id: str | None  # None for the last
    flag: str  # hashed answer
    key_salt: bytes
    content: str  # plain JSON for the first challenge, sealed for the others
    solution: str  # always sealed


@dataclass(frozen=True)
class ChallengeContent:
    """What the player sees while the challenge is open (column `content`)."""

    story: str
    facts: tuple[Fact, ...]
    task: str
    answer_label: str
    placeholder: str
    starter_sql: str
    rules: tuple[str, ...]
    column_notes: dict[str, str]
    hints: tuple[str, ...]
    shop: Shop | None  # the webshop of the challenge, None for most (app/shop/)


@dataclass(frozen=True)
class SolutionContent:
    """What the player sees once it is solved (column `solution`). finale only for the last."""

    note: str
    why: str
    prevent_title: str
    prevent_text: str
    finale: Finale | None


class ContentDB:
    def __init__(self, path: Path, dataset_id: str = "example"):
        """Reads the plain part of content.db and the sealed texts of one dataset.

        dataset_id: for now every player gets the example dataset. With several datasets, the
        seed of the player chooses one (sections 7 and 8).
        """
        path = Path(path)
        if not path.exists():
            raise ContentError(
                f"{path} does not exist. Build it in backend/ with: python -m tools.build_content"
            )
        con = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)  # read-only
        try:
            self._load(con, dataset_id)
        except sqlite3.Error as e:
            raise ContentError(f"{path} is not a valid content.db: {e}") from None
        finally:
            con.close()

    # -- plain, always readable --

    def storylines(self) -> list[StorylineInfo]:
        return list(self._storylines)

    def challenges(self) -> list[ChallengeInfo]:
        """All challenges, storyline by storyline, in the order the player solves them."""
        return [self._challenges[cid] for s in self._storylines for cid in s.challenge_ids]

    def find(self, challenge_id: str) -> ChallengeInfo | None:
        return self._challenges.get(challenge_id)

    def storyline(self, storyline_id: str) -> StorylineInfo:
        return next(s for s in self._storylines if s.id == storyline_id)

    def tables_for(self, info: ChallengeInfo) -> Tables:
        """The published tables of one challenge, for its sandbox and the schema panel."""
        return {name: self._tables[name] for name in info.tables}

    # -- the answer --

    def key_for(self, info: ChallengeInfo, answer: str) -> bytes | None:
        """The key if the answer is right, else None (sections 14 to 16).

        The matching normalized form gives the key, so every accepted spelling gives the same key.
        """
        form = find_match(candidates(info.answer_kind, answer, info.answer_prefix), info.flag)
        return None if form is None else derive_key(form, info.key_salt)

    # -- sealed, needs a key --

    def open_content(self, info: ChallengeInfo, previous_key: bytes | None) -> ChallengeContent:
        """Story, facts, hints ... The first challenge needs no key, every other one the key of
        the previous challenge. ValueError if the key is missing or wrong."""
        if info.previous_id is None:
            text = info.content
        elif previous_key is None:
            raise ValueError(f"{info.id} is locked: the key of {info.previous_id} is missing")
        else:
            text = open_sealed(previous_key, info.content)
        data = json.loads(text)
        return ChallengeContent(
            story=data["story"],
            # .get: a content.db built before the notebook label has no "notebook"
            facts=tuple(
                Fact(f["label"], f["value"], f.get("notebook", False)) for f in data["facts"]
            ),
            task=data["task"],
            answer_label=data["answer_label"],
            placeholder=data["placeholder"],
            starter_sql=data["starter_sql"],
            rules=tuple(data["rules"]),
            column_notes=dict(data["column_notes"]),
            hints=tuple(data["hints"]),
            # .get: a content.db built before shops existed has no "shop"
            shop=Shop(**data["shop"]) if data.get("shop") else None,
        )

    def open_solution(self, info: ChallengeInfo, key: bytes) -> SolutionContent:
        """Note, why, prevent and the finale. Needs the key of this challenge. ValueError if wrong."""
        data = json.loads(open_sealed(key, info.solution))
        finale = data["finale"]
        return SolutionContent(
            note=data["note"],
            why=data["why"],
            prevent_title=data["prevent_title"],
            prevent_text=data["prevent_text"],
            finale=Finale(**finale) if finale else None,
        )

    # -- loading --

    def _load(self, con: sqlite3.Connection, dataset_id: str) -> None:
        meta = dict(con.execute("SELECT key, value FROM meta"))
        if meta.get("schema_version") != SCHEMA_VERSION:
            raise ContentError(
                f"content.db has schema version {meta.get('schema_version')}, the game needs "
                f"{SCHEMA_VERSION}. Build it again: python -m tools.build_content"
            )
        if con.execute("SELECT 1 FROM datasets WHERE id = ?", (dataset_id,)).fetchone() is None:
            raise ContentError(f"content.db has no dataset {dataset_id!r}")

        order: dict[str, list[str]] = {}
        for storyline_id, challenge_id in con.execute(
            "SELECT storyline_id, id FROM challenges ORDER BY storyline_id, position"
        ):
            order.setdefault(storyline_id, []).append(challenge_id)

        self._storylines = tuple(
            StorylineInfo(sid, title, blurb, tuple(order.get(sid, ())))
            for sid, title, blurb in con.execute(
                "SELECT id, title, blurb FROM storylines ORDER BY position"
            )
        )

        sealed = {
            cid: (flag, bytes.fromhex(salt), content, solution)
            for cid, flag, salt, content, solution in con.execute(
                "SELECT challenge_id, flag, key_salt, content, solution "
                "FROM dataset_challenges WHERE dataset_id = ?",
                (dataset_id,),
            )
        }
        self._challenges: dict[str, ChallengeInfo] = {}
        for cid, sid, position, title, difficulty, kind, prefix, tables in con.execute(
            "SELECT id, storyline_id, position, title, difficulty, answer_kind, answer_prefix, "
            "tables FROM challenges"
        ):
            ids = order[sid]
            flag, salt, content, solution = sealed[cid]
            self._challenges[cid] = ChallengeInfo(
                id=cid,
                storyline_id=sid,
                position=position,
                title=title,
                difficulty=difficulty,
                answer_kind=kind,
                answer_prefix=prefix,
                tables=tuple(json.loads(tables)),
                previous_id=ids[position - 1] if position > 0 else None,
                next_id=ids[position + 1] if position + 1 < len(ids) else None,
                flag=flag,
                key_salt=salt,
                content=content,
                solution=solution,
            )

        self._tables = {
            name: json.loads(data)
            for name, data in con.execute(
                "SELECT name, data FROM dataset_tables WHERE dataset_id = ?", (dataset_id,)
            )
        }
