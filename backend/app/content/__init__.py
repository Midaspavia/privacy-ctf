"""The game content, read from content.db. The game reads nothing else (no source/ in here).

- schema.sql: the tables of content.db (made by tools/build_content.py)
- reader.py: ContentDB, reads content.db and opens the sealed texts with keys
- model.py: the data classes of the plain-text sources in source/ (only data, no secrets)
- highlights.py: the **highlighted** values in a note
"""

from .model import READ_ONLY, Challenge, Fact, Finale, Storyline
from .reader import ChallengeContent, ChallengeInfo, ContentDB, ContentError, SolutionContent

__all__ = [
    "READ_ONLY",
    "Challenge",
    "ChallengeContent",
    "ChallengeInfo",
    "ContentDB",
    "ContentError",
    "Fact",
    "Finale",
    "SolutionContent",
    "Storyline",
]
