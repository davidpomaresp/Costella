"""Fingerprint the songs listed in catalog/songs.csv and store them in SQLite.

Usage:
    python scripts/ingest.py                      # every song in the catalog found in music/
    python scripts/ingest.py --db data/test.db
    python scripts/ingest.py --synthetic 500      # add 500 synthetic songs (for scale benchmarks only)

Songs already in the database are skipped, so it is safe to run it again
after adding new songs to the catalog.
"""

from __future__ import annotations

import argparse
import csv
import time

import _setup_path  # noqa: F401
from _setup_path import ROOT

from constela import config, db
from constela.audio import load_audio
from constela.fingerprint import fingerprint
from constela.synth import random_song

DEFAULT_DB = ROOT / "data" / "constela.db"
CATALOG = ROOT / "catalog" / "songs.csv"
MUSIC = ROOT / "music"


def ingest_catalog(conn, catalog=CATALOG, music_dir=MUSIC) -> None:
    with open(catalog, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    print(f"{len(rows)} songs in the catalog")
    for row in rows:
        path = music_dir / row["file_name"]
        if row.get("split", "db").strip() == "holdout":
            continue  # kept out on purpose to test "unknown"
        if db.song_exists(conn, row["file_name"]):
            continue
        if not path.exists():
            print(f"  missing file, skipped: {path.name}")
            continue
        start = time.perf_counter()
        samples, sr = load_audio(path)
        hashes = fingerprint(samples, sr)
        db.add_song(conn, row["file_name"], row["title"], row["artist"], row["license"],
                    row["source_url"], len(samples) / sr, hashes)
        print(f"  + {row['title']} - {row['artist']}: {len(hashes)} hashes "
              f"({time.perf_counter() - start:.1f} s)")


def ingest_synthetic(conn, n: int, seconds: float = 180.0) -> None:
    first = db.count_songs(conn)
    for i in range(first, first + n):
        name = f"synthetic_{i:05d}"
        if db.song_exists(conn, name):
            continue
        hashes = fingerprint(random_song(100_000 + i, seconds), config.SAMPLE_RATE)
        db.add_song(conn, name, name, "synthetic", "n/a", "generated", seconds, hashes)
        if (i - first + 1) % 50 == 0:
            print(f"  {i - first + 1}/{n} synthetic songs")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--synthetic", type=int, default=0, help="add N synthetic songs instead of the catalog")
    args = parser.parse_args()

    DEFAULT_DB.parent.mkdir(exist_ok=True)
    conn = db.connect(args.db)
    # Bulk inserts are faster without the index; we build it once at the end.
    db.drop_index(conn)
    if args.synthetic:
        ingest_synthetic(conn, args.synthetic)
    else:
        ingest_catalog(conn)
    print("Building index on fingerprints(hash)...")
    db.create_index(conn)
    print(f"Done: {db.count_songs(conn)} songs, {db.count_fingerprints(conn):,} fingerprints in {args.db}")


if __name__ == "__main__":
    main()
