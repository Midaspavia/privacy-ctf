"""JSON bodies of the API, as Pydantic models.

Every model mirrors one interface in frontend/src/app/models.ts (same names, same fields).
Field names are camelCase on purpose: they are sent to the frontend exactly as written here,
so the Python code and the TypeScript contract can be compared line by line.

Request bodies are not in models.ts (the frontend sends them inline, see api.service.ts).
They are defined at the end of this file and also enforce the input limits.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

# --- Responses (1:1 with models.ts) -------------------------------------------------------

Status = Literal["locked", "open", "solved"]
Difficulty = Literal["Easy", "Medium", "Hard"]


class SessionInfo(BaseModel):
    """POST /api/session"""

    code: str
    created: bool


class ChallengeSummary(BaseModel):
    id: str
    title: str
    difficulty: Difficulty
    status: Status


class Storyline(BaseModel):
    """GET /api/storylines (the endpoint returns a list of these)"""

    id: str
    title: str
    # from the easiest to the hardest of its challenges, e.g. "Easy → Hard", or "Hard" if all are
    difficulty: str
    blurb: str
    challenges: list[ChallengeSummary]


class Column(BaseModel):
    name: str
    type: str
    # Optional in models.ts ("note?: string"): the field is left out of the JSON when unset,
    # instead of being sent as null.
    note: str | None = Field(default=None, exclude_if=lambda v: v is None)


class TableInfo(BaseModel):
    name: str
    columns: list[Column]


class Fact(BaseModel):
    """One entry of Challenge.facts."""

    label: str
    value: str
    # true if the value comes from the notebook (a note of an earlier challenge)
    notebook: bool


class NotePart(BaseModel):
    """A piece of a note. highlight = a value worth remembering, shown highlighted."""

    text: str
    highlight: bool


class NotebookEntry(BaseModel):
    """The note of one solved challenge. GET /api/notebook returns a list of these."""

    challengeId: str
    title: str
    # the whole note as plain text
    note: str
    # the same note in parts, to show the highlighted values
    noteParts: list[NotePart]


class Finale(BaseModel):
    headline: str
    summary: str
    lesson: str


class Solution(BaseModel):
    """Shown after a challenge is solved."""

    note: str
    noteParts: list[NotePart]
    why: str
    preventTitle: str
    preventText: str
    nextChallengeId: str | None
    # only set on the last challenge of a storyline
    finale: Finale | None


class Challenge(BaseModel):
    """GET /api/challenges/{id}"""

    id: str
    storylineId: str
    storylineTitle: str
    title: str
    difficulty: Difficulty
    status: Status
    story: str
    facts: list[Fact]
    task: str
    answerLabel: str
    placeholder: str
    starterSql: str
    tables: list[TableInfo]
    # what the SQL sandbox allows in this challenge
    rules: list[str]
    wrongAnswers: int
    # only the hints that are unlocked so far
    hints: list[str]
    # set when the challenge is solved
    solution: Solution | None
    # true if the challenge has a webshop (GET /api/challenges/{id}/shop)
    hasShop: bool
    # the notes of the solved earlier challenges of this storyline, in order
    notebook: list[NotebookEntry]


# One cell of a query result. SQLite also returns floats and bytes (BLOB);
# the sandbox has to turn bytes into a string before building the response.
SqlValue = str | int | float | None


class StatementResult(BaseModel):
    """The rows of one statement in QueryResponse.results"""

    sql: str
    columns: list[str]
    rows: list[list[SqlValue]]
    rowCount: int
    truncated: bool


class QueryResponse(BaseModel):
    """POST /api/challenges/{id}/query. columns to truncated: the last statement with rows."""

    columns: list[str]
    rows: list[list[SqlValue]]
    rowCount: int
    truncated: bool
    message: str | None
    results: list[StatementResult]


class AnswerResponse(BaseModel):
    """POST /api/challenges/{id}/answer"""

    correct: bool
    wrongAnswers: int
    hints: list[str]
    solution: Solution | None


class SqlExample(BaseModel):
    title: str
    sql: str
    explanation: str


class SqlTopic(BaseModel):
    """A group of examples with the same goal, like "Combine tables"."""

    title: str
    examples: list[SqlExample]


class SqlMistake(BaseModel):
    problem: str
    wrong: str
    right: str


class SqlHelp(BaseModel):
    """GET /api/sql-help: the SQL help next to the editor (app/sql_help.py)."""

    intro: str
    topics: list[SqlTopic]
    mistakes: list[SqlMistake]
    moreLabel: str
    moreUrl: str


class ErrorBody(BaseModel):
    """Body of every error response (HTTP 4xx). Called ApiError in models.ts.

    Renamed here because errors.ApiError is already the exception that produces this body.
    Only used to document the error responses; errors.py builds the JSON itself.
    """

    error: str


# --- Requests (not in models.ts) ----------------------------------------------------------

# Leading and trailing spaces are removed first, so "   " counts as empty and is rejected (400).
# An empty answer must not count as a wrong answer (API.md); rejecting it here guarantees that.
SqlText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=5000)]
AnswerText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


class SessionRequest(BaseModel):
    """Body of POST /api/session: { code }"""

    # Format (4 to 32 characters) is checked in the endpoint with player.check_code,
    # so the error text is the same as for the X-Game-Code header.
    code: str


class QueryRequest(BaseModel):
    """Body of POST /api/challenges/{id}/query: { sql }"""

    sql: SqlText


class AnswerRequest(BaseModel):
    """Body of POST /api/challenges/{id}/answer: { answer }"""

    answer: AnswerText


# -- webshop (docs/shop-entscheide.md). Money is in Rappen (1250 = CHF 12.50). --


class ShopProduct(BaseModel):
    productId: str
    product: str
    category: str
    price: int  # Rappen


class ShopPurchase(BaseModel):
    """One bought item, like a line on a receipt."""

    saleId: int
    productId: str
    product: str
    price: int  # Rappen, the price paid
    boughtAt: str  # ISO 8601, UTC, e.g. "2026-11-16T14:03:12+00:00"


class Shop(BaseModel):
    """GET /api/challenges/{id}/shop, and the answer to a purchase"""

    name: str
    card: str  # the loyalty card of the player
    week: str  # the week written into every purchase
    balance: int  # Rappen left
    topup: int  # Rappen added by one solved captcha
    products: list[ShopProduct]
    purchases: list[ShopPurchase]  # oldest first


MAX_QUANTITY = 10  # per purchase, so a typo like 1000 cannot spend everything at once


class Captcha(BaseModel):
    """GET /api/challenges/{id}/shop/captcha: a new captcha to top up the balance"""

    captchaId: str
    svg: str  # an SVG image made only of strokes, shown as it is


class TopupRequest(BaseModel):
    """Body of POST /api/challenges/{id}/shop/topup: { captchaId, solution }"""

    captchaId: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=64)]
    solution: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=20)]


class PurchaseRequest(BaseModel):
    """Body of POST /api/challenges/{id}/shop/purchases: { productId, quantity }"""

    productId: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32)]
    quantity: Annotated[int, Field(ge=1, le=MAX_QUANTITY)] = 1


MAX_CART_LINES = 30  # more than the catalogue has, so a whole cart always fits


class CheckoutRequest(BaseModel):
    """Body of POST /api/challenges/{id}/shop/checkout: { items: [{ productId, quantity }] }"""

    items: Annotated[list[PurchaseRequest], Field(min_length=1, max_length=MAX_CART_LINES)]
