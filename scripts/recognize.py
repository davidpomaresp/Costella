"""Recognize an audio clip against the database.

Usage:
    python scripts/recognize.py clip.wav
    python scripts/recognize.py music/some_song.mp3 --start 30 --seconds 8
"""

from __future__ import annotations

import argparse

import _setup_path  # noqa: F401
from ingest import DEFAULT_DB

from constela import db
from constela.audio import load_audio
from constela.recognizer import recognize


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("clip")
    parser.add_argument("--db", default=str(DEFAULT_DB))
    parser.add_argument("--start", type=float, default=0.0, help="cut the clip from this second")
    parser.add_argument("--seconds", type=float, default=None, help="... and keep this many seconds")
    args = parser.parse_args()

    samples, sr = load_audio(args.clip)
    a = int(args.start * sr)
    b = None if args.seconds is None else a + int(args.seconds * sr)
    samples = samples[a:b]

    result = recognize(db.connect(args.db), samples, sr)
    if result.known:
        s = result.song
        print(f"{s.title} - {s.artist}  (starts at {result.offset_s:.1f} s in the song)")
        print(f"license: {s.license}  source: {s.source_url}")
    else:
        print("I don't know this song.")
    print(f"score {result.score} vs next song {result.second_score} | "
          f"{result.n_query_hashes} query hashes | search {result.search_ms:.1f} ms")


if __name__ == "__main__":
    main()
