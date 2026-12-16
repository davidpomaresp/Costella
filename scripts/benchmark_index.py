"""Measure search time with and without the index on fingerprints(hash).

The queries are made of real fingerprints taken from the database itself
(a random 8-second window of a random song), so no audio files are needed.

Usage:
    python scripts/benchmark_index.py
    python scripts/benchmark_index.py --db data/synthetic.db --queries 20

Note: SQLite can build a temporary "automatic index" by itself when it sees a
join on an unindexed column. To measure the real cost of having no index we
turn that off with PRAGMA automatic_index = OFF.
"""

from __future__ import annotations

import argparse
import random
import statistics
import time

import numpy as np

import _setup_path  # noqa: F401
from ingest import DEFAULT_DB

from constela import config, db

WINDOW_FRAMES = int(8 * config.SAMPLE_RATE / config.HOP_SIZE)  # 8 seconds


def sample_queries(conn, n: int, seed: int = 0) -> list[np.ndarray]:
    rng = random.Random(seed)
    songs = [s for s in db.list_songs(conn) if s.n_hashes > 0]
    queries = []
    for _ in range(n):
        song = rng.choice(songs)
        rows = conn.execute("SELECT hash, offset FROM fingerprints WHERE song_id = ?", (song.id,)).fetchall()
        arr = np.array(rows, dtype=np.int64)
        start = rng.randint(0, max(0, int(arr[:, 1].max()) - WINDOW_FRAMES))
        window = arr[(arr[:, 1] >= start) & (arr[:, 1] < start + WINDOW_FRAMES)].copy()
        window[:, 1] -= start
        queries.append(window)
    return queries


def time_queries(conn, queries) -> list[float]:
    times = []
    for q in queries:
        t0 = time.perf_counter()
        db.match_hashes(conn, q)
        times.append((time.perf_counter() - t0) * 1000)
    return times


def query_plan(conn) -> str:
    rows = conn.execute("EXPLAIN QUERY PLAN " + db.MATCH_QUERY, (20,)).fetchall()
    return "\n".join("    " + r[-1] for r in rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--queries", type=int, default=10)
    args = parser.parse_args()

    conn = db.connect(args.db)
    conn.execute("PRAGMA automatic_index = OFF")
    print(f"{db.count_songs(conn)} songs, {db.count_fingerprints(conn):,} fingerprints")
    queries = sample_queries(conn, args.queries)
    print(f"{args.queries} queries, ~{int(np.mean([len(q) for q in queries]))} hashes each\n")

    db.create_index(conn)
    conn.execute("CREATE TEMP TABLE IF NOT EXISTS query_hashes (hash INTEGER NOT NULL, offset INTEGER NOT NULL)")
    print("WITH index - query plan:\n" + query_plan(conn))
    with_idx = time_queries(conn, queries)

    db.drop_index(conn)
    print("WITHOUT index - query plan:\n" + query_plan(conn))
    without_idx = time_queries(conn, queries[: max(1, args.queries // 5)])  # slow: fewer runs
    db.create_index(conn)

    m1, m2 = statistics.median(with_idx), statistics.median(without_idx)
    print(f"\nmedian search time WITH index:    {m1:10.1f} ms")
    print(f"median search time WITHOUT index: {m2:10.1f} ms")
    print(f"the index makes the search {m2 / m1:.0f}x faster")


if __name__ == "__main__":
    main()
