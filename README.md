# Privacy CTF

A capture-the-flag game about privacy: you re-identify people in "anonymised" datasets with SQL.
Every challenge tells a short story, gives you a few public facts and one or more published
tables. Find the person, or what the data gives away about them.

The game runs only on your computer. Nothing is sent anywhere.

## About this repository

A capture-the-flag game built in a ZHAW project to teach privacy attacks: Angular and TypeScript frontend, Python (FastAPI) backend, SQLite. This is the player version for my portfolio: it contains no solutions, test code or commit history.

### My contribution (Midas Pavia Dominguez)

- Worked on both the frontend (Angular) and the backend (FastAPI), starting with the first playable prototype in React
- Game rules, progress storage and REST endpoints
- SQL sandbox that runs player queries safely (allowed statements and functions, limits)
- Waiting time after repeated wrong answers, with tests

## What you need

- Python 3.12 or newer
- Node.js 20.19+ (or 22.12+ / 24+)

## Set up once

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd ../frontend
npm install
```

On Windows, use `python` instead of `python3`.

## Play

Two terminals, the backend first:

```bash
# Terminal 1
cd backend
source .venv/bin/activate        # Windows (PowerShell): .venv\Scripts\Activate.ps1
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

```bash
# Terminal 2
cd frontend
npm start
```

Then open <http://localhost:4200>. Choose a game code: it keeps your progress. Stop the game with
`Ctrl+C` in both terminals.

## Rules

- A storyline is solved challenge by challenge. The next one opens when the previous one is solved.
- Hint 1 unlocks after 3 wrong answers, hint 2 after 5. From the 5th wrong answer on, you wait
  5 minutes after every wrong answer.
- Solve it with SQL. Guessing is slow on purpose.
- Some challenges have a webshop. Every item you buy becomes a row in the data. Your balance is
  limited, and you can top it up by CHF 10 with a captcha.
