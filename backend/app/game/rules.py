"""The rules of the game: which challenge is open, when hints unlock, when the player has to wait.
Change a number here to change the game. Whether an answer is right: ContentDB.key_for
(app/content/reader.py)."""

from __future__ import annotations

import math
from datetime import datetime

from typing import AbstractSet

from ..content.reader import ChallengeInfo
from ..storage import Progress

HINTS_AFTER = (3, 5)  # one number per hint: hint 1 after 3 wrong answers, hint 2 after 5
WAIT_AFTER = 5  # from the 5th wrong answer on, every wrong answer means waiting (UC7)
WAIT_SECONDS = 5 * 60  # how long: 5 minutes


def status(info: ChallengeInfo, solved: AbstractSet[str]) -> str:
    """locked, solved or open. Locked comes first: the texts of a challenge only open with the key
    of the previous one, even if this one has a key of its own (after an update that changed the
    answer of the previous one, docs/backend-entscheide.md section 25)."""
    if info.previous_id is not None and info.previous_id not in solved:
        return "locked"
    return "solved" if info.id in solved else "open"


def unlocked_hints(hints: tuple[str, ...], wrong_answers: int) -> list[str]:
    return [hint for hint, needed in zip(hints, HINTS_AFTER) if wrong_answers >= needed]


def seconds_to_wait(challenge_id: str, progress: Progress, now: datetime) -> int:
    """How long the player still has to wait before answering this challenge again. 0 = now.
    It slows down guessing in the game (docs/backend-entscheide.md, section 24)."""
    last_wrong = progress.last_wrong.get(challenge_id)
    if last_wrong is None or progress.wrong(challenge_id) < WAIT_AFTER:
        return 0
    left = WAIT_SECONDS - (now - last_wrong).total_seconds()
    return min(WAIT_SECONDS, max(0, math.ceil(left)))  # min: in case the clock was set back
