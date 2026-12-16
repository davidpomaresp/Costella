"""Record a clip from the microphone and (optionally) recognize it.

Usage:
    python scripts/record.py                    # record 8 s and recognize
    python scripts/record.py --seconds 5 --save recordings/test.wav
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import sounddevice as sd  # only records/plays audio
import soundfile as sf

import _setup_path  # noqa: F401
from ingest import DEFAULT_DB

from constela import config, db
from constela.recognizer import recognize


def record(seconds: float, sr: int = config.SAMPLE_RATE) -> np.ndarray:
    print(f"Recording {seconds:.0f} s... play the song near the microphone")
    audio = sd.rec(int(seconds * sr), samplerate=sr, channels=1, dtype="float32")
    sd.wait()
    return audio[:, 0].astype(np.float64)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--seconds", type=float, default=8)
    parser.add_argument("--save", type=Path, default=None, help="also save the recording (git-ignored folder)")
    parser.add_argument("--db", default=str(DEFAULT_DB))
    args = parser.parse_args()

    samples = record(args.seconds)
    if args.save:
        args.save.parent.mkdir(parents=True, exist_ok=True)
        sf.write(args.save, samples, config.SAMPLE_RATE)
        print(f"saved {args.save}")

    result = recognize(db.connect(args.db), samples)
    if result.known:
        print(f"-> {result.song.title} - {result.song.artist} (at {result.offset_s:.1f} s)")
    else:
        print("-> I don't know this song.")
    print(f"score {result.score} vs {result.second_score}, search {result.search_ms:.1f} ms")


if __name__ == "__main__":
    main()
