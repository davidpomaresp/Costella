"""Recognize a clip: fingerprint it, search the database, decide."""

from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass

import numpy as np

from constela import config, db
from constela.fingerprint import fingerprint, frames_to_seconds


@dataclass
class Result:
    song: db.Song | None       # None means "I don't know this song"
    score: int                 # aligned hashes of the best candidate
    second_score: int          # best score of any OTHER song
    offset_s: float            # where in the song the clip starts
    n_query_hashes: int
    search_ms: float           # time spent in the database query

    @property
    def known(self) -> bool:
        return self.song is not None


def decide(
    candidates: list[tuple[int, int, int]],
    min_score: int = config.MIN_MATCH_SCORE,
    min_ratio: float = config.MIN_SCORE_RATIO,
) -> tuple[int | None, int, int, int]:
    """Pick the winner, or None for "unknown".

    Two rules, both must hold:
      * enough aligned hashes (``score >= min_score``): a handful of
        coincidences can happen by chance in a large database;
      * a clear winner (``score >= min_ratio * second``): if two different
        songs are almost tied, we'd rather say "I don't know" than guess.

    Returns:
        (song_id or None, best_score, second_score, delta)
    """
    if not candidates:
        return None, 0, 0, 0
    best_song, delta, best = candidates[0]
    second = next((s for song, _, s in candidates[1:] if song != best_song), 0)
    if best < min_score or best < min_ratio * second:
        return None, best, second, delta
    return best_song, best, second, delta


def recognize(conn: sqlite3.Connection, samples: np.ndarray, sample_rate: int = config.SAMPLE_RATE) -> Result:
    hashes = fingerprint(samples, sample_rate)
    start = time.perf_counter()
    candidates = db.match_hashes(conn, hashes)
    search_ms = (time.perf_counter() - start) * 1000
    song_id, score, second, delta = decide(candidates)
    song = db.get_song(conn, song_id) if song_id is not None else None
    return Result(song, score, second, frames_to_seconds(delta), len(hashes), search_ms)
