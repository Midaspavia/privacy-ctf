"""The FastAPI app. All endpoints are under /api (see frontend/API.md).

Start it in the folder backend/. It only listens on this computer (docs/backend-entscheide.md,
section 11):

    uvicorn app.main:app --host 127.0.0.1 --port 8000

The parts:
    routes.py    the endpoints, they only call the GameService
    sql_help.py  the texts of the SQL help next to the editor (fixed, the same for everyone)
    game/        GameService: what happens on start, query, answer, reset
    content/     reads content.db: storylines, tables, hashed answers, sealed texts
    storage/     game.db: players and progress
    sandbox/     runs the SQL of the player
    shop/        the webshop of a challenge (injury-4)
    errors.py, player.py, schemas.py, normalize.py, hashing.py
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI

from .content.reader import ContentDB
from .errors import install_error_handlers
from .game import GameService
from .routes import router
from .settings import Settings
from .shop.routes import router as shop_router
from .shop.service import ShopService
from .storage import Store


def create_app(settings: Settings | None = None) -> FastAPI:
    """Builds the app. Tests pass their own settings (a temporary game.db, a built content.db)."""
    settings = settings or Settings.from_env()
    store = Store(settings.game_db)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # on start, not on import: a missing content.db stops the start with a clear message
        content = ContentDB(settings.content_db)  # later: the dataset of the player's seed
        store.create_tables()
        app.state.game = GameService(content=content, store=store)
        app.state.shop = ShopService(game=app.state.game, store=store)
        yield

    app = FastAPI(title="Privacy CTF", lifespan=lifespan)
    install_error_handlers(app)
    app.include_router(router)
    app.include_router(shop_router)
    return app


app = create_app()
