-- content.db: everything the game shows, made by the build script from source/ (step 8).
-- The game only reads this file, it never writes to it.
--
-- Rule: nothing in here gives away an answer in plain text (docs/backend-entscheide.md, 16 to 18).
--   plain     what the player may see at any time
--   sealed    "aesgcm$<nonce>$<ciphertext>" (app/sealing.py), opened with a key from an answer
--   hashed    "scrypt$n$r$p$<salt>$<hash>" (app/hashing.py), never opened, only compared

-- Facts about the file itself, e.g. ('schema_version', '1') and ('built_at', '2026-11-13T...').
CREATE TABLE meta (
    key    TEXT PRIMARY KEY,
    value  TEXT NOT NULL
);

-- Storylines. All plain: the start page lists them before anything is solved.
CREATE TABLE storylines (
    id          TEXT PRIMARY KEY,        -- 'injury'
    position    INTEGER NOT NULL UNIQUE, -- order on the start page
    title       TEXT NOT NULL,
    blurb       TEXT NOT NULL
);

-- Challenges, the part that is the same in every dataset. All plain:
-- the start page shows the title of every challenge, also of locked ones.
CREATE TABLE challenges (
    id             TEXT PRIMARY KEY,     -- 'injury-2'
    storyline_id   TEXT NOT NULL REFERENCES storylines (id),
    position       INTEGER NOT NULL,     -- 0 = first challenge of the storyline
    title          TEXT NOT NULL,
    difficulty     TEXT NOT NULL CHECK (difficulty IN ('Easy', 'Medium', 'Hard')),
    answer_kind    TEXT NOT NULL CHECK (answer_kind IN ('count', 'id', 'text')),
    answer_prefix  TEXT NOT NULL DEFAULT '',  -- 'T' for T-1234, only for kind 'id' (section 14)
    tables         TEXT NOT NULL,        -- JSON list of the table names in its sandbox
    UNIQUE (storyline_id, position)
);

-- One dataset = one set of published tables and answers (section 7). The seed of a player picks
-- one of them (section 8). For now there is only the example dataset.
CREATE TABLE datasets (
    id  TEXT PRIMARY KEY                 -- 'example'
);

-- The published (anonymised) tables of a dataset. Plain: the player queries them anyway.
CREATE TABLE dataset_tables (
    dataset_id  TEXT NOT NULL REFERENCES datasets (id),
    name        TEXT NOT NULL,           -- 'squad'
    data        TEXT NOT NULL,           -- JSON {"columns": [...], "rows": [...]}
    PRIMARY KEY (dataset_id, name)
);

-- What depends on the answer, per dataset and challenge. Per dataset, because the texts name
-- the answers ("Striker = athlete T-1234"), and other data has other answers.
CREATE TABLE dataset_challenges (
    dataset_id    TEXT NOT NULL REFERENCES datasets (id),
    challenge_id  TEXT NOT NULL REFERENCES challenges (id),

    -- hashed: the normalized answer (section 15)
    flag          TEXT NOT NULL CHECK (flag LIKE 'scrypt$%'),

    -- plain: the salt for the key of THIS answer (section 16). Must stay the same when the
    -- build script runs again, or saved keys in game.db stop working (section 18).
    key_salt      TEXT NOT NULL,         -- hex

    -- What the player sees while the challenge is open: story, facts, task, answer label,
    -- placeholder, starter SQL, rules, column notes, hints. JSON.
    -- plain for the first challenge of a storyline, sealed with the key of the PREVIOUS
    -- challenge for every other one (section 6).
    content       TEXT NOT NULL,

    -- What the player sees once it is solved: note, why, prevent title and text, and for the
    -- last challenge also the finale of the storyline. JSON, always sealed with the key of
    -- THIS challenge (section 5).
    solution      TEXT NOT NULL CHECK (solution LIKE 'aesgcm$%'),

    PRIMARY KEY (dataset_id, challenge_id)
);
