"""game.db: the players and their progress (docs/backend-entscheide.md, section 2).

- schema.sql: the tables
- store.py: Store, every read and write, always with ? parameters
"""

from .store import Progress, Store

__all__ = ["Progress", "Store"]
