"""The game: what happens when the player starts, queries, answers and resets.

- service.py: GameService, one method per action (the routes in app/routes.py call it)
- rules.py: open or locked, when hints unlock, the waiting time
"""

from .service import GameService

__all__ = ["GameService"]
