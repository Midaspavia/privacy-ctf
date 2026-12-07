"""The endpoints of frontend/API.md. Each one only calls the GameService (the SQL help returns
fixed text), no game rules here.

Errors are ApiError (app/errors.py), the game code comes from app/player.py.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from .game import GameService
from .player import check_code, game_code
from .schemas import (
    AnswerRequest,
    AnswerResponse,
    Challenge,
    NotebookEntry,
    QueryRequest,
    QueryResponse,
    SessionInfo,
    SessionRequest,
    SqlHelp,
    Storyline,
)
from .sql_help import SQL_HELP


def game_service(request: Request) -> GameService:
    """The one GameService of the app (built in main.create_app)."""
    return request.app.state.game


# For the parameters of the endpoints: `code: Code, game: Game`
Code = Annotated[str, Depends(game_code)]
Game = Annotated[GameService, Depends(game_service)]

router = APIRouter(prefix="/api")


@router.get("/health")
def health() -> dict:
    """Only checks that the backend is running. Not part of the contract in API.md."""
    return {"status": "ok"}


@router.post("/session")
def start_session(body: SessionRequest, game: Game) -> SessionInfo:
    # The code in the body is checked here, so the error text is the same as for the header.
    return game.start_session(check_code(body.code))


@router.get("/storylines")
def storylines(code: Code, game: Game) -> list[Storyline]:
    return game.storylines(code)


@router.get("/challenges/{challenge_id}")
def challenge(challenge_id: str, code: Code, game: Game) -> Challenge:
    return game.challenge(code, challenge_id)


@router.post("/challenges/{challenge_id}/query")
def run_query(challenge_id: str, body: QueryRequest, code: Code, game: Game) -> QueryResponse:
    return game.run_query(code, challenge_id, body.sql)


@router.post("/challenges/{challenge_id}/answer")
def submit_answer(challenge_id: str, body: AnswerRequest, code: Code, game: Game) -> AnswerResponse:
    return game.submit_answer(code, challenge_id, body.answer)


@router.get("/notebook")
def notebook(code: Code, game: Game) -> list[NotebookEntry]:
    return game.notebook(code)


@router.get("/sql-help")
def sql_help() -> SqlHelp:
    """Fixed text, the same for every player, so no game code is needed."""
    return SQL_HELP


@router.delete("/progress", status_code=204)
def reset_progress(code: Code, game: Game) -> Response:
    game.reset_progress(code)
    return Response(status_code=204)


@router.delete("/challenges/{challenge_id}/progress", status_code=204)
def reset_challenge(challenge_id: str, code: Code, game: Game) -> Response:
    game.reset_challenge(code, challenge_id)
    return Response(status_code=204)
