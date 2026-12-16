"""SQLite storage with hand-written SQL (no ORM).

Two tables (see sql/schema.sql):
    songs(id, file_name, title, artist, license, source_url, duration_s, n_hashes)
    fingerprints(hash, song_id, offset)

The only query that must be fast is "give me every row with this hash".
Without an index SQLite has to read the whole fingerprints table (millions of
rows) for that; with a B-tree index on ``hash`` it jumps straight to the
matching rows, like the index at the back of a book.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

import numpy as np

SCHEMA = (Path(__file__).parent / "sql" / "schema.sql").read_text()

CREATE_HASH_INDEX = "CREATE INDEX IF NOT EXISTS idx_fingerprints_hash ON fingerprints(hash)"
DROP_HASH_INDEX = "DROP INDEX IF EXISTS idx_fingerprints_hash"

# The heart of the search, entirely in SQL.
# For every query hash that also appears in the database, compute
#     delta = offset_in_song - offset_in_query
# If the clip really comes from a song, all its true matches share the SAME
# delta (the moment of the song where the recording started). Random matches
# spread over many deltas. So we count rows per (song, delta) and the
# tallest group wins.
MATCH_QUERY = """
SELECT f.song_id,
       f.offset - q.offset AS delta,
       COUNT(*)            AS score
FROM query_hashes AS q
JOIN fingerprints AS f ON f.hash = q.hash
GROUP BY f.song_id, delta
ORDER BY score DESC
LIMIT ?
"""


@dataclass
class Song:
    id: int
    file_name: str
    title: str
    artist: str
    license: str
    source_url: str
    duration_s: float
    n_hashes: int


def connect(path: str | Path = ":memory:") -> sqlite3.Connection:
    """Open (or create) the database and make sure the schema exists."""
    conn = sqlite3.connect(str(path))
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA)
    return conn


def create_index(conn: sqlite3.Connection) -> None:
    conn.execute(CREATE_HASH_INDEX)
    conn.commit()


def drop_index(conn: sqlite3.Connection) -> None:
    conn.execute(DROP_HASH_INDEX)
    conn.commit()


def has_index(conn: sqlite3.Connection) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'index' AND name = 'idx_fingerprints_hash'"
    ).fetchone()
    return row is not None


def add_song(
    conn: sqlite3.Connection,
    file_name: str,
    title: str,
    artist: str,
    license: str,
    source_url: str,
    duration_s: float,
    hashes: np.ndarray,
) -> int:
    """Insert a song and all its (hash, offset) rows in one transaction."""
    with conn:  # commits at the end, or rolls back everything on error
        cur = conn.execute(
            "INSERT INTO songs (file_name, title, artist, license, source_url, duration_s, n_hashes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (file_name, title, artist, license, source_url, duration_s, len(hashes)),
        )
        song_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO fingerprints (hash, song_id, offset) VALUES (?, ?, ?)",
            ((int(h), song_id, int(o)) for h, o in hashes),
        )
    return song_id


def song_exists(conn: sqlite3.Connection, file_name: str) -> bool:
    return conn.execute("SELECT 1 FROM songs WHERE file_name = ?", (file_name,)).fetchone() is not None


def get_song(conn: sqlite3.Connection, song_id: int) -> Song | None:
    row = conn.execute(
        "SELECT id, file_name, title, artist, license, source_url, duration_s, n_hashes "
        "FROM songs WHERE id = ?",
        (song_id,),
    ).fetchone()
    return Song(*row) if row else None


def list_songs(conn: sqlite3.Connection) -> list[Song]:
    rows = conn.execute(
        "SELECT id, file_name, title, artist, license, source_url, duration_s, n_hashes "
        "FROM songs ORDER BY id"
    ).fetchall()
    return [Song(*r) for r in rows]


def count_songs(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM songs").fetchone()[0]


def count_fingerprints(conn: sqlite3.Connection) -> int:
    return conn.execute("SELECT COUNT(*) FROM fingerprints").fetchone()[0]


def match_hashes(conn: sqlite3.Connection, hashes: np.ndarray, limit: int = 20) -> list[tuple[int, int, int]]:
    """Run the matching query for a clip's hashes.

    Args:
        hashes: (n, 2) array of (hash, offset) from the recorded clip.

    Returns:
        Up to ``limit`` rows of (song_id, delta, score), best first.
    """
    # The clip's hashes go into a temporary table so the whole search is a
    # single JOIN + GROUP BY executed inside SQLite.
    conn.execute("CREATE TEMP TABLE IF NOT EXISTS query_hashes (hash INTEGER NOT NULL, offset INTEGER NOT NULL)")
    conn.execute("DELETE FROM query_hashes")
    conn.executemany("INSERT INTO query_hashes (hash, offset) VALUES (?, ?)", ((int(h), int(o)) for h, o in hashes))
    rows = conn.execute(MATCH_QUERY, (limit,)).fetchall()
    conn.execute("DELETE FROM query_hashes")
    return rows
