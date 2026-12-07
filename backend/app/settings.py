"""Settings from environment variables, with defaults for playing locally."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    # game.db: players and progress, created on the first start (folder data/ is not in git)
    game_db: Path = BACKEND_DIR / "data" / "game.db"
    # content.db: texts, tables, hashed answers, made by tools/build_content.py, only read
    content_db: Path = BACKEND_DIR / "content.db"

    @classmethod
    def from_env(cls) -> Settings:
        """PRIVACY_CTF_GAME_DB=/some/path/game.db and PRIVACY_CTF_CONTENT_DB=/some/path/content.db
        put the databases somewhere else."""
        default = cls()
        return cls(
            game_db=Path(os.environ.get("PRIVACY_CTF_GAME_DB", default.game_db)),
            content_db=Path(os.environ.get("PRIVACY_CTF_CONTENT_DB", default.content_db)),
        )
