"""Brings a player's answer into one fixed form before it is hashed.

A hash only matches if the input is exactly the same, character by character. The stand-in in
the browser compared loosely ("T-1234" = "1234", "seven" = "7", "...knee..." contains
"knee"). This module reproduces that looseness by normalizing first, so that all accepted
spellings of an answer end up as the same string.

There are three kinds of answers (see docs/backend-entscheide.md, section 4 and 14):

- "count": a number, e.g. "7" or "seven"         -> "7"
- "id":    an id with a known prefix, e.g. "T-1234", "t1234", "1234" -> "1234"
- "text":  free text that must contain a keyword  -> every word on its own

`candidates()` returns the list of strings to hash. The answer is correct if the hash of
any candidate equals the stored hash.
"""

import re
from typing import Literal

Kind = Literal["count", "id", "text"]

# English number words, as in the stand-in ("six", "four", "two"); 0 to 20 is enough for the game
NUMBER_WORDS = {
    word: str(n)
    for n, word in enumerate(
        "zero one two three four five six seven eight nine ten eleven twelve thirteen "
        "fourteen fifteen sixteen seventeen eighteen nineteen twenty".split()
    )
}

# A "word" is a run of letters and digits; spaces, commas, hyphens etc. separate words
#Regex for short just all numbers or words without '_' and non-word symbols like ! - ....
WORD = re.compile(r"[^\W_]+")


def basic(answer: str) -> str:
    """Lower case, no spaces at the start and end, one space between words. ß -> ss"""
    return " ".join(answer.casefold().split())


def normalize_count(answer: str) -> str:
    """"6", " 6 ", "06" and "Six" all become "6". Anything else is returned unchanged (and is wrong)."""
    a = basic(answer)
    a = NUMBER_WORDS.get(a, a)
    # isascii(): "²" counts as a digit in Python, but int("²") fails
    return str(int(a)) if a.isascii() and a.isdigit() else a


def normalize_id(answer: str, prefix: str) -> str:
    """Removes spaces, hyphens and the prefix: "T-1234", "t 1234", "1234" all become "1234".

    The prefix (e.g. "T" for athletes) is not secret: every id in the table has it. It must be
    known, because "drop the first letter" would break ids whose body starts with a letter.
    """
    a = re.sub(r"[\s-]", "", answer.casefold())
    p = re.sub(r"[\s-]", "", prefix.casefold())
    return a.removeprefix(p) if p else a


def normalize_text(answer: str) -> list[str]:
    """Splits the answer into words: "Knee sprain, grade 1" -> ["knee", "sprain", "grade", "1"].

    Duplicates are removed, the order stays (fewer hashes to compute).

    WORD.findall = removes special chars like ! - ....

    dict.fromkeys = creates a mapping of keys(words) and value Null if the word is entered 2 times
    the second one gets replaced by Null
    """
    return list(dict.fromkeys(WORD.findall(answer.casefold())))


def candidates(kind: Kind, answer: str, prefix: str = "") -> list[str]:
    """All strings that are hashed and compared with the stored hash of the challenge."""
    if kind == "count":
        return [normalize_count(answer)]
    if kind == "id":
        return [normalize_id(answer, prefix)]
    if kind == "text":
        return normalize_text(answer)
    raise ValueError(f"unknown answer kind: {kind}")
