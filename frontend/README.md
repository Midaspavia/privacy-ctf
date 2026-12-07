# Privacy CTF: Angular frontend

Simple Angular frontend for the Privacy CTF (ZHAW). Players re-identify people in "anonymised"
datasets with SQL. The frontend only displays things: it shows the story, lets the player run SQL
and submit an answer. Data, SQL execution, answer checking, hints and progress belong to the
backend behind `/api`. The endpoints are listed in [API.md](API.md).

Design is not a goal yet. Plain HTML, no UI library.

## Run it

Requires Node.js 20.19+, 22.12+ or 24+ (Angular 21).

```bash
npm install
npm start          # http://localhost:4200
```

Commit `package-lock.json` after the first `npm install`, so that everybody gets the same versions.

`npm run build` writes static files to `dist/`.

## Backend

Every `/api` request goes to the Python backend in `backend/` (see `backend/README.md`).
Start it on port 8000. `npm start` forwards `/api` to it (`proxy.conf.json`).

The browser stand-in that answered the requests before (`src/app/dev-backend/`) was removed on
12.11.2026. It contained every answer in plain text.

## Structure

```
src/app/
  app.ts, app.config.ts, app.routes.ts   shell, providers, two routes
  models.ts                              the API contract as TypeScript interfaces
  api.service.ts                         one method per endpoint
  player.ts                              game code (localStorage) and the X-Game-Code header
  errors.ts                              error text of a failed call
  pages/home.ts                          storylines, challenge list, notebook, game code
  pages/challenge.ts                     task, story, notebook, tables, SQL editor, answer, hints, explanation
  note.ts                                one note of the notebook, with the highlighted values
  sql-help.ts                            SQL help next to the editor: examples by goal, common mistakes
  shop/shop.ts                           webshop of a challenge: products, balance, captcha, receipts
tools/xlsx_to_instance.py                spreadsheet -> instance.json (tables of an example instance)
```
