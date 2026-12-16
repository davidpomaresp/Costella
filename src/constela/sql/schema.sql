-- One row per song in the database.
CREATE TABLE IF NOT EXISTS songs (
    id          INTEGER PRIMARY KEY,          -- alias of SQLite's rowid
    file_name   TEXT    NOT NULL UNIQUE,
    title       TEXT    NOT NULL,
    artist      TEXT    NOT NULL,
    license     TEXT    NOT NULL,
    source_url  TEXT    NOT NULL,
    duration_s  REAL    NOT NULL,
    n_hashes    INTEGER NOT NULL DEFAULT 0
);

-- One row per fingerprint: "this hash appears in this song at this frame".
-- Millions of rows: keep it narrow (three integers, no text).
CREATE TABLE IF NOT EXISTS fingerprints (
    hash      INTEGER NOT NULL,
    song_id   INTEGER NOT NULL REFERENCES songs(id) ON DELETE CASCADE,
    offset    INTEGER NOT NULL                    -- anchor frame inside the song
);
