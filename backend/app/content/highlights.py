"""Values worth remembering in a note are written between two asterisks in source/storylines/:

    note="Striker = athlete **A-1234**. Left after 2.1 km on **2026-01-01** ..."

The backend splits the note into parts, the frontend shows the highlighted parts in a box. The text
never becomes HTML: every part is sent and shown as plain text, so a note cannot inject markup.
"""

from __future__ import annotations

MARK = "**"


def split_highlights(text: str) -> list[tuple[str, bool]]:
    """'athlete **A-1234**.' -> [('athlete ', False), ('A-1234', True), ('.', False)].

    ValueError if a ** has no partner, so a typo in a note stops tools/build_content.py.
    """
    pieces = text.split(MARK)
    if len(pieces) % 2 == 0:
        raise ValueError(f'"{MARK}" without a partner in: {text}')
    return [(piece, index % 2 == 1) for index, piece in enumerate(pieces) if piece]


def without_highlights(text: str) -> str:
    """The note as plain text: 'athlete **A-1234**.' -> 'athlete A-1234.'"""
    return text.replace(MARK, "")
