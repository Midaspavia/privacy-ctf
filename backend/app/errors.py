"""Errors in the format of API.md: HTTP 4xx with the body {"error": "text"}.

By default FastAPI answers with {"detail": ...}, and with 422 on invalid input.
The handlers here turn every error into the format the frontend expects.
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException


class ApiError(Exception):
    """An error the player should see. The frontend shows the text unchanged."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": message})


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def api_error(_: Request, e: ApiError) -> JSONResponse:
        return error(e.status, e.message)

    @app.exception_handler(RequestValidationError)
    async def invalid_input(_: Request, e: RequestValidationError) -> JSONResponse:
        # 400 instead of 422, with the first problem as text, e.g. "Invalid input: sql: Field required"
        first = e.errors()[0]
        where = ".".join(str(part) for part in first["loc"] if part != "body")
        return error(400, f"Invalid input: {where}: {first['msg']}")

    @app.exception_handler(HTTPException)
    async def http_error(_: Request, e: HTTPException) -> JSONResponse:
        # e.g. 404 for an unknown path or 405 for a wrong method
        return error(e.status_code, str(e.detail))
