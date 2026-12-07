# API

The endpoints the frontend calls. The backend has to serve exactly these. JSON in, JSON out. The
TypeScript interfaces of all bodies are in `src/app/models.ts`, the calls are in
`src/app/api.service.ts`. The Python backend in `backend/` serves them.

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/session` | start or resume a player, the backend builds the player's data on first use |
| GET | `/api/storylines` | storylines with the status of each challenge |
| GET | `/api/challenges/{id}` | everything needed to show one challenge |
| POST | `/api/challenges/{id}/query` | run SQL in this player's sandbox of this challenge |
| POST | `/api/challenges/{id}/answer` | check an answer |
| GET | `/api/notebook` | notes of all solved challenges |
| GET | `/api/sql-help` | examples and common mistakes for the SQL help, the same for every player |
| DELETE | `/api/progress` | reset the progress of this player |
| DELETE | `/api/challenges/{id}/progress` | reset one solved challenge and the later ones of its storyline |

## Conventions

- **Player.** Every request carries the header `X-Game-Code: ctf-48f6`, an anonymous game code
  without personal data. A request without it gets 400. Only `GET /api/sql-help` does not need it.
- **Errors.** HTTP 4xx with the body `{ "error": "text" }`. The frontend shows the text as it is.
  400: invalid input, SQL not allowed, SQL error. 403: challenge is locked. 404: unknown id.
  429: too many wrong answers, the player has to wait (see the answer below).
- **Order.** The first challenge of a storyline is `open`. The next one opens when the previous
  one is `solved`. A locked challenge answers 403 on GET, query and answer.
- **Per-player content.** `story`, `facts` and `tables` may contain values that differ per
  player. The frontend shows them unchanged.

## POST /api/session

```json
// request
{ "code": "ctf-48f6" }
// response 200
{ "code": "ctf-48f6", "created": true }
```

## GET /api/storylines

```json
[
  {
    "id": "injury",
    "title": "The Hidden Injury",
    "difficulty": "Easy → Hard",
    "blurb": "FC Lagerstrasse's star player is out ...",
    "challenges": [
      { "id": "injury-1", "title": "The squad list", "difficulty": "Easy", "status": "solved" },
      { "id": "injury-2", "title": "The training data", "difficulty": "Medium", "status": "open" },
      { "id": "injury-3", "title": "The physio clinic", "difficulty": "Medium", "status": "locked" }
    ]
  }
]
```

`status` is `locked`, `open` or `solved`. `difficulty` of a challenge is `Easy`, `Medium` or `Hard`.
`difficulty` of a storyline is the range of its challenges (`Easy → Hard`), or one level if all
challenges have the same. Ids of the example instance: `injury-1` to `injury-3`, `injury-loyalty`,
`injury-4`, `coop-1` to `coop-3`, `keycard-1` to `keycard-3`.

## GET /api/challenges/{id}

```json
{
  "id": "injury-1",
  "storylineId": "injury",
  "storylineTitle": "The Hidden Injury",
  "title": "The squad list",
  "difficulty": "Easy",
  "status": "open",
  "story": "FC Lagerstrasse's star player has missed two matches. ...",
  "facts": [{ "label": "Position", "value": "Forward", "notebook": false }],
  "task": "How many players in the squad could be the star player?",
  "answerLabel": "Number of players",
  "placeholder": "e.g. 5",
  "starterSql": "SELECT * FROM squad\nLIMIT 10;",
  "tables": [
    {
      "name": "squad",
      "columns": [
        { "name": "player_id", "type": "INTEGER" },
        { "name": "age", "type": "TEXT" }
      ]
    }
  ],
  "rules": ["Only SELECT queries are allowed."],
  "wrongAnswers": 0,
  "hints": [],
  "solution": null,
  "hasShop": false,
  "notebook": []
}
```

- `tables[].columns[].note` is optional (a constraint such as `PRIMARY KEY (must be unique)`).
- `hints` holds only the hints that are unlocked (see answers below).
- `solution` is `null` until the challenge is solved, then the object from the answer response.
- `hasShop` is `true` if the challenge has a webshop (see below), so the frontend shows it.
- `facts[].notebook` is `true` if the player found the value in an earlier challenge. The frontend
  shows a "Notebook" label next to it.
- `notebook` holds the notes of the solved earlier challenges of the same storyline, in order, as in
  `GET /api/notebook`. Empty for the first challenge. The challenge's own note is in `solution`.

## POST /api/challenges/{id}/query

```json
// request
{ "sql": "SELECT COUNT(*) FROM squad WHERE position = 'Forward';" }
// response 200
{
  "columns": ["COUNT(*)"], "rows": [[6]], "rowCount": 1, "truncated": false, "message": null,
  "results": [
    { "sql": "SELECT COUNT(*) FROM squad WHERE position = 'Forward';",
      "columns": ["COUNT(*)"], "rows": [[6]], "rowCount": 1, "truncated": false }
  ]
}
// response 400
{ "error": "no such table: players" }
```

- Cell values are strings, numbers or `null`.
- `message` is optional text shown above the table (for example "Inserted 2 row(s) ...", or the
  "N candidates left" feedback of the old mockup). `null` when there is nothing to say.
- `results` holds one entry per statement that returns rows, in order, with its SQL text. The
  frontend shows all of them. `columns` to `truncated` repeat the last entry (empty when no
  statement returned rows), so older clients still work.

## POST /api/challenges/{id}/answer

```json
// request
{ "answer": "5" }
// response 200, wrong
{ "correct": false, "wrongAnswers": 1, "hints": [], "solution": null }
// response 200, correct
{
  "correct": true,
  "wrongAnswers": 1,
  "hints": [],
  "solution": {
    "note": "The squad list holds: 6 forwards, ...",
    "noteParts": [
      { "text": "The squad list holds: ", "highlight": false },
      { "text": "6 forwards", "highlight": true },
      { "text": ", ...", "highlight": false }
    ],
    "why": "This release is protected. ...",
    "preventTitle": "k-anonymity as a baseline",
    "preventText": "Generalise the quasi-identifiers ...",
    "nextChallengeId": "injury-2",
    "finale": null
  }
}
```

- `note` is the note as plain text. `noteParts` is the same note in parts: `highlight: true` marks a
  value worth remembering, which the frontend highlights. Every part is plain text, never HTML.
- `nextChallengeId` is `null` on the last challenge of a storyline. Then `finale` is
  `{ "headline": "...", "summary": "...", "lesson": "..." }`, otherwise `null`.
- An empty answer is 400 and does not count as wrong.
- From the 5th wrong answer on, the player waits 5 minutes after every wrong answer before this
  challenge takes an answer again. An answer while waiting gets
  `429 { "error": "Too many wrong answers. You can answer again in 4 min 12 s." }`. It is neither
  checked nor counted. The view, the hints, queries and other challenges work as usual.

## GET /api/challenges/{id}/shop

The webshop of a challenge (today only `injury-4`, the pharmacy). Every bought item becomes a row
in the challenge's tables: the player's card in `pharmacy_customers`, one sale in `pharmacy_sales`.
Money is in **Rappen** (`1250` = CHF 12.50), the frontend formats it.

```json
{
  "name": "Apotheke Kreis 5 – Webshop",
  "card": "K-29999",
  "week": "2026-W17",
  "balance": 6000,
  "topup": 1000,
  "products": [
    { "productId": "P-101", "product": "Paracetamol 500 mg", "category": "Pain relief", "price": 490 }
  ],
  "purchases": [
    { "saleId": 99001, "productId": "P-101", "product": "Paracetamol 500 mg", "price": 490,
      "boughtAt": "2026-11-16T14:03:12+00:00" }
  ]
}
```

- `balance`: what is left. `topup`: what one solved captcha adds.
- `purchases`: oldest first, `boughtAt` in UTC.
- 404 if the challenge has no shop, 403 while it is locked.

## POST /api/challenges/{id}/shop/purchases

Body `{ "productId": "P-101", "quantity": 2 }`, `quantity` from 1 to 10, default 1. Answers with the
shop as above.

- All or nothing: if the items cost more than the balance, nothing is bought:
  `400 { "error": "Not enough balance: this costs CHF 4.90, you have CHF 0.10. Solve a captcha to top up." }`
- An unknown product is `400 { "error": "Unknown product: P-999" }`.

## POST /api/challenges/{id}/shop/checkout

Body `{ "items": [{ "productId": "P-103", "quantity": 2 }, { "productId": "P-101" }] }`: the whole
cart, 1 to 30 lines, `quantity` from 1 to 10 per line, default 1. Answers with the shop as above.
This is what the frontend uses.

- All or nothing, as for a single purchase: too little balance or one unknown product, and nothing
  is bought (same errors as above).

## GET /api/challenges/{id}/shop/captcha

A new captcha to top up the balance. It replaces an open captcha of this player and challenge.

```json
{ "captchaId": "3f9a1c0b7e2d4a65", "svg": "<svg xmlns=\"http://www.w3.org/2000/svg\" ...>...</svg>" }
```

- `svg` is a complete SVG image, 260 x 90, made only of strokes (no text). The frontend shows it
  as it is.
- The captcha is valid for 10 minutes and for one try.

## POST /api/challenges/{id}/shop/topup

Body `{ "captchaId": "3f9a1c0b7e2d4a65", "solution": "K7MX4R" }`. Upper and lower case and spaces do
not matter. If the solution is right, the balance grows by `topup` (CHF 10.00) and the answer is the
shop as above.

- A wrong, used or expired captcha is `400 { "error": "Wrong or expired captcha. Try a new one." }`.
  Every try uses the captcha up, right or wrong: get a new one for the next try.

## GET /api/notebook

```json
[
  {
    "challengeId": "injury-1",
    "title": "The squad list",
    "note": "The squad list holds: 6 forwards, ...",
    "noteParts": [{ "text": "The squad list holds: ", "highlight": false }, "..."]
  }
]
```

One entry per solved challenge, in storyline order. `note` and `noteParts` as in the answer above.

## GET /api/sql-help

```json
{
  "intro": "The examples use two made-up tables, customers and sales. ...",
  "topics": [
    {
      "title": "Combine tables",
      "examples": [
        {
          "title": "Rows that match in both tables: JOIN",
          "sql": "SELECT c.customer_no, c.postcode, s.week, s.product\nFROM sales s\n...",
          "explanation": "ON says which columns belong together. Rows without a partner disappear."
        }
      ]
    }
  ],
  "mistakes": [
    { "problem": "Text needs single quotes.", "wrong": "WHERE week = 2026-W03", "right": "WHERE week = '2026-W03'" }
  ],
  "moreLabel": "SQLite: the SELECT statement",
  "moreUrl": "https://www.sqlite.org/lang_select.html"
}
```

Fixed text from `backend/app/sql_help.py`, the same for every player, so no `X-Game-Code` is
needed. The examples use made-up tables and say nothing about a challenge. The frontend shows
every text as text, never as HTML.

## DELETE /api/progress

204 without a body. Resets solved challenges, wrong answers and webshop purchases of this player. The player's data
stays the same.

## DELETE /api/challenges/{id}/progress

204 without a body. Resets one solved challenge and all later challenges of its storyline (they
are opened with its key): solved, wrong answers, waiting time and webshop purchases. Other
storylines stay. 400 if the challenge is not solved (so a reset cannot skip the waiting time),
404 if unknown.

## What the backend has to do

**Data per player.** The backend builds the published tables of a player from a seed (game code
plus a secret of the server) with the ITS Privacy Lab functions. Raw data, pseudonym mapping and
answers stay on the server. The example instance is the result of one seed.

**SQL sandbox** (rules from `PrivacyCTF_Challenge_Overview_v2_new.xlsx`).

- One database per player and challenge with only the published tables of that challenge.
- Allowed: `SELECT` and `WITH`. Everything else is 400.
- Every run is `BEGIN ... ROLLBACK`, nothing the SQL does persists.
- Return at most 500 rows (`truncated: true`) and stop slow queries.
- Pharmacy: the player has `SELECT` on the view `pharmacy_sales`, but no access to the raw
  table. The view shows a product only if it has at least 3 sales, otherwise `*`, counted live on
  every query. New sales come only from the webshop: every bought item is a row in
  `pharmacy_sales` (the player's card, the shop's week), and the card is a row in
  `pharmacy_customers`. Purchases persist per player until a reset.
- Log every query and every answer.

**Answers and hints.**

- Compare the answer with the key of this player. Ignore case and extra spaces. Ids may be
  accepted without their prefix (`1234` for `T-1234`).
- Count wrong answers per player and challenge. Hint 1 is unlocked at 3 wrong answers, hint 2 at 5.
  `hints` contains the unlocked ones in order.
- From the 5th wrong answer on, wait 5 minutes after every wrong answer (UC7, 429 above).
- A correct answer solves the challenge and opens the next. A repeated correct answer is
  answered `correct` again.

**Not in the backend yet.** The "N candidates left" feedback. It needs the target of the player, so
it belongs on the server (send it in `message`).
