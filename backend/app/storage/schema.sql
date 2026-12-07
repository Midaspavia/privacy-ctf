-- game.db: the players and their progress. One SQLite file, created on the first start.
-- No answers and no log in here (docs/backend-entscheide.md, sections 3 and 11).

CREATE TABLE IF NOT EXISTS players (
    id          INTEGER PRIMARY KEY,
    code        TEXT NOT NULL UNIQUE,  -- the anonymous game code, nothing else about the person
    created_at  TEXT NOT NULL
);

-- One row per player and challenge, once the player has answered it at least once.
-- locked/open is not stored: it follows from the solved challenges (app/game/rules.py).
CREATE TABLE IF NOT EXISTS progress (
    player_id      INTEGER NOT NULL REFERENCES players (id),
    challenge_id   TEXT NOT NULL,
    wrong_answers  INTEGER NOT NULL DEFAULT 0,
    solved_at      TEXT,  -- NULL = not solved yet
    last_wrong_at  TEXT,  -- time of the last wrong answer, for the waiting time (rules.py)
    -- key from the right answer (hex, app/sealing.py). It opens the solution of this challenge
    -- and the content of the next one in content.db (sections 6 and 16). NULL = not solved yet.
    challenge_key  TEXT,
    PRIMARY KEY (player_id, challenge_id)
);

-- Webshop (docs/shop-entscheide.md). One row per bought item. It becomes a row of the shop's
-- sales table in the sandbox of the challenge (for injury-4: pharmacy_sales).
CREATE TABLE IF NOT EXISTS shop_purchases (
    player_id     INTEGER NOT NULL REFERENCES players (id),
    challenge_id  TEXT NOT NULL,
    sale_id       INTEGER NOT NULL,  -- Shop.first_sale_id, then counting up per player
    product_id    TEXT NOT NULL,     -- e.g. 'P-101', from the shop's catalogue
    price         INTEGER NOT NULL,  -- Rappen, the price at the time of the purchase
    bought_at     TEXT NOT NULL,     -- UTC, shown to the player like on a receipt
    PRIMARY KEY (player_id, challenge_id, sale_id)
);

-- One row per solved captcha: Shop.topup Rappen added to the balance.
CREATE TABLE IF NOT EXISTS shop_topups (
    player_id     INTEGER NOT NULL REFERENCES players (id),
    challenge_id  TEXT NOT NULL,
    amount        INTEGER NOT NULL,  -- Rappen
    topped_up_at  TEXT NOT NULL      -- UTC
);
