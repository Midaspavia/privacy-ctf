"""Validation of the game code."""

import re
from typing import Annotated

from fastapi import Header

from .errors import ApiError

# 4 to 32 characters: letters, digits, "-" and "_" (the frontend creates e.g. "ctf-48f6")
CODE = re.compile(r"[A-Za-z0-9_-]{4,32}")


def check_code(code: str | None) -> str:
    """Returns the code or raises a 400 error."""
    if not code:
        raise ApiError(400, "Missing game code")
    if not CODE.fullmatch(code):
        raise ApiError(400, "Invalid game code: use 4 to 32 letters, digits, '-' or '_'")
    return code


def game_code(x_game_code: Annotated[str | None, Header()] = None) -> str:
    """Dependency for the endpoints: reads the header X-Game-Code and checks it.

    FastAPI turns the parameter name x_game_code into the header "x-game-code" automatically.
    """
    return check_code(x_game_code)
