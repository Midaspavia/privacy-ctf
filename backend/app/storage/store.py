"""Reads and writes game.db (schema.sql). Every value goes in as a ? parameter."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Sequence

from ..shop.models import NotEnoughBalance, Purchase

SCHEMA = Path(__file__).with_name("schema.sql")

# Columns added to schema.sql after the first version. An older game.db gets them on start.
LATER_COLUMNS = (
    ("progress", "last_wrong_at", "TEXT"),
    ("progress", "challenge_key", "TEXT"),
)


@dataclass(frozen=True)
class Progress:
    """The progress of one player."""

    solved: frozenset[str] = frozenset()  # ids of the solved challenges = those with a key
    wrong_answers: dict[str, int] = field(default_factory=dict)  # challenge id -> count
    last_wrong: dict[str, datetime] = field(default_factory=dict)  # challenge id -> time (UTC)
    # challenge id -> key from the right answer. It opens the solution of this challenge and
    # the content of the next one (app/sealing.py, docs/backend-entscheide.md section 16).
    keys: dict[str, bytes] = field(default_factory=dict)

    def wrong(self, challenge_id: str) -> int:
        return self.wrong_answers.get(challenge_id, 0)


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)

    def create_tables(self) -> None:
        """Creates the file and the tables if they do not exist yet. Safe to call on every start."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(SCHEMA.read_text(encoding="utf-8"))
            for table, column, kind in LATER_COLUMNS:  # names from the code, not from a player
                if column not in [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]:
                    conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {kind}")

    def add_player(self, code: str) -> bool:
        """Registers the game code. True if it is new."""
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT OR IGNORE INTO players (code, created_at) VALUES (?, ?)", (code, _now())
            )
            return cursor.rowcount == 1

    def progress(self, code: str) -> Progress:
        """Solved challenges and wrong answers. Empty for a code that has not played yet."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT p.challenge_id, p.wrong_answers, p.solved_at, p.last_wrong_at, "
                "p.challenge_key "
                "FROM progress p JOIN players pl ON pl.id = p.player_id "
                "WHERE pl.code = ?",
                (code,),
            ).fetchall()
        return Progress(
            # solved means: there is a key (section 25). solved_at alone is a row from before keys.
            solved=frozenset(cid for cid, _, _, _, key in rows if key is not None),
            wrong_answers={cid: wrong for cid, wrong, _, _, _ in rows},
            last_wrong={
                cid: datetime.fromisoformat(last) for cid, _, _, last, _ in rows if last is not None
            },
            keys={cid: bytes.fromhex(key) for cid, _, _, _, key in rows if key is not None},
        )

    def record_answer(
        self, code: str, challenge_id: str, correct: bool, key: bytes | None = None
    ) -> Progress:
        """Until the challenge is solved, a correct answer solves it and a wrong one counts
        (with its time, for the waiting time). After that nothing changes any more.
        The answer itself is not stored, only the key derived from it (app/sealing.py).

        A row that was solved before keys existed gets its key when it is answered right again
        (docs/backend-entscheide.md, section 25)."""
        with self._connect() as conn:
            player = self._player_id(conn, code)
            conn.execute(
                "INSERT OR IGNORE INTO progress (player_id, challenge_id) VALUES (?, ?)",
                (player, challenge_id),
            )
            if correct:
                conn.execute(
                    "UPDATE progress SET solved_at = COALESCE(solved_at, ?), challenge_key = ? "
                    "WHERE player_id = ? AND challenge_id = ? AND challenge_key IS NULL",
                    (_now(), key.hex() if key else None, player, challenge_id),
                )
            else:
                conn.execute(
                    "UPDATE progress SET wrong_answers = wrong_answers + 1, last_wrong_at = ? "
                    "WHERE player_id = ? AND challenge_id = ? AND challenge_key IS NULL",
                    (_now(), player, challenge_id),
                )
        return self.progress(code)

    def forget_keys(self, code: str, challenge_ids: list[str]) -> None:
        """Deletes keys that no longer open content.db. The challenges count as not solved again,
        wrong answers and the waiting time stay (docs/backend-entscheide.md, section 25)."""
        with self._connect() as conn:
            conn.executemany(
                "UPDATE progress SET challenge_key = NULL "
                "WHERE player_id = (SELECT id FROM players WHERE code = ?) AND challenge_id = ?",
                [(code, cid) for cid in challenge_ids],
            )

    def reset(self, code: str, challenge_ids: list[str] | None = None) -> None:
        """Forgets solved challenges, wrong answers, keys, purchases and top-ups: of all
        challenges, or only of challenge_ids. The game code stays registered."""
        where = "player_id = (SELECT id FROM players WHERE code = ?)"
        if challenge_ids is not None:
            where += f" AND challenge_id IN ({', '.join('?' * len(challenge_ids))})"
        with self._connect() as conn:
            for table in ("progress", "shop_purchases", "shop_topups"):  # names from the code
                conn.execute(f"DELETE FROM {table} WHERE {where}", (code, *(challenge_ids or [])))

    # -- webshop (docs/shop-entscheide.md) --

    def purchases(self, code: str, challenge_id: str) -> list[Purchase]:
        """The items the player bought in the shop of this challenge, oldest first."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT s.sale_id, s.product_id, s.price, s.bought_at "
                "FROM shop_purchases s JOIN players pl ON pl.id = s.player_id "
                "WHERE pl.code = ? AND s.challenge_id = ? ORDER BY s.sale_id",
                (code, challenge_id),
            ).fetchall()
        return [Purchase(sid, pid, price, datetime.fromisoformat(at)) for sid, pid, price, at in rows]

    def topped_up(self, code: str, challenge_id: str) -> int:
        """Rappen the player added with captchas in the shop of this challenge."""
        with self._connect() as conn:
            return conn.execute(
                "SELECT COALESCE(SUM(t.amount), 0) "
                "FROM shop_topups t JOIN players pl ON pl.id = t.player_id "
                "WHERE pl.code = ? AND t.challenge_id = ?",
                (code, challenge_id),
            ).fetchone()[0]

    def balance(self, code: str, challenge_id: str, start_balance: int) -> int:
        """Rappen left: start balance + top-ups - everything bought. Reading registers no one."""
        with self._connect() as conn:
            row = conn.execute("SELECT id FROM players WHERE code = ?", (code,)).fetchone()
            return start_balance if row is None else _balance(conn, row[0], challenge_id, start_balance)

    def buy(
        self,
        code: str,
        challenge_id: str,
        items: Sequence[tuple[str, int]],
        *,
        first_sale_id: int,
        start_balance: int,
    ) -> list[Purchase]:
        """Buys items, given as (product_id, price in Rappen). All or nothing.

        Raises NotEnoughBalance if they cost more than the balance. The check and the purchase
        are one transaction (BEGIN IMMEDIATE), so two clicks at the same time cannot both spend
        the same money.
        """
        with self._connect() as conn:
            conn.execute("BEGIN IMMEDIATE")  # lock for writing before reading the balance
            player = self._player_id(conn, code)
            balance = _balance(conn, player, challenge_id, start_balance)
            cost = sum(price for _, price in items)
            if cost > balance:
                raise NotEnoughBalance(balance, cost)
            last = conn.execute(
                "SELECT MAX(sale_id) FROM shop_purchases WHERE player_id = ? AND challenge_id = ?",
                (player, challenge_id),
            ).fetchone()[0]
            next_id = first_sale_id if last is None else last + 1
            now = _now()
            bought = [
                (player, challenge_id, next_id + i, product_id, price, now)
                for i, (product_id, price) in enumerate(items)
            ]
            conn.executemany(
                "INSERT INTO shop_purchases "
                "(player_id, challenge_id, sale_id, product_id, price, bought_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                bought,
            )
        return [Purchase(sid, pid, price, datetime.fromisoformat(at)) for _, _, sid, pid, price, at in bought]

    def top_up(self, code: str, challenge_id: str, amount: int) -> None:
        """Adds Rappen to the balance of the shop of this challenge (one solved captcha)."""
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO shop_topups (player_id, challenge_id, amount, topped_up_at) "
                "VALUES (?, ?, ?, ?)",
                (self._player_id(conn, code), challenge_id, amount, _now()),
            )

    # -- helpers --

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        """A connection for one unit of work: commit at the end, rollback on an error."""
        conn = sqlite3.connect(self.path, timeout=5)
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    @staticmethod
    def _player_id(conn: sqlite3.Connection, code: str) -> int:
        """The id of the player, registered on first use."""
        conn.execute(
            "INSERT OR IGNORE INTO players (code, created_at) VALUES (?, ?)", (code, _now())
        )
        return conn.execute("SELECT id FROM players WHERE code = ?", (code,)).fetchone()[0]


def _balance(conn: sqlite3.Connection, player: int, challenge_id: str, start_balance: int) -> int:
    spent = conn.execute(
        "SELECT COALESCE(SUM(price), 0) FROM shop_purchases WHERE player_id = ? AND challenge_id = ?",
        (player, challenge_id),
    ).fetchone()[0]
    added = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM shop_topups WHERE player_id = ? AND challenge_id = ?",
        (player, challenge_id),
    ).fetchone()[0]
    return start_balance + added - spent


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
