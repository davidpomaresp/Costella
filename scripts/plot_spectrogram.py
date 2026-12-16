"""Plot the spectrogram of a WAV file (or of a synthetic demo signal).

Usage (from the repository root, with the venv active):
    python scripts/plot_spectrogram.py music/001_some_song.wav
    python scripts/plot_spectrogram.py music/001_some_song.wav --seconds 20 --out output/song.png
    python scripts/plot_spectrogram.py --demo
    python scripts/plot_spectrogram.py music/001_some_song.wav --seconds 10 --peaks

``--peaks`` draws the constellation map (the peaks used for fingerprints) on top.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from constela.audio import DEFAULT_SAMPLE_RATE, load_audio  # noqa: E402
from constela.peaks import find_peaks  # noqa: E402
from constela.spectrogram import compute_spectrogram  # noqa: E402


def demo_signal(sr: int = DEFAULT_SAMPLE_RATE, seconds: float = 4.0) -> np.ndarray:
    """A 'chirp' that rises from 200 Hz to 4 kHz plus a steady 1 kHz tone."""
    t = np.arange(int(sr * seconds)) / sr
    f0, f1 = 200.0, 4000.0
    phase = 2 * np.pi * (f0 * t + (f1 - f0) * t**2 / (2 * seconds))
    return 0.5 * np.sin(phase) + 0.2 * np.sin(2 * np.pi * 1000 * t)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("wav", nargs="?", help="path to a .wav file")
    parser.add_argument("--demo", action="store_true", help="use a synthetic signal instead of a file")
    parser.add_argument("--seconds", type=float, default=None, help="only use the first N seconds")
    parser.add_argument("--peaks", action="store_true", help="overlay the peaks (constellation map)")
    parser.add_argument("--out", type=Path, default=None, help="save the figure here instead of showing it")
    args = parser.parse_args()

    if args.demo:
        samples, sr, title = demo_signal(), DEFAULT_SAMPLE_RATE, "Demo: chirp 200 Hz -> 4 kHz + 1 kHz tone"
    elif args.wav:
        samples, sr = load_audio(args.wav)
        title = Path(args.wav).name
    else:
        parser.error("give a .wav path or --demo")

    if args.seconds is not None:
        samples = samples[: int(args.seconds * sr)]

    freqs, times, mags = compute_spectrogram(samples, sr)
    db = 20 * np.log10(mags + 1e-10)  # decibels: our ears hear on a log scale

    fig, ax = plt.subplots(figsize=(12, 5))
    mesh = ax.pcolormesh(times, freqs, db, shading="auto", cmap="magma", vmin=db.max() - 80, vmax=db.max())
    fig.colorbar(mesh, ax=ax, label="Magnitude (dB)")
    if args.peaks:
        peaks = find_peaks(mags)
        ax.scatter(times[peaks[:, 0]], freqs[peaks[:, 1]], s=12, c="cyan", marker="x", label=f"{len(peaks)} peaks")
        ax.legend(loc="upper right")
    ax.set(xlabel="Time (s)", ylabel="Frequency (Hz)", title=title)
    fig.tight_layout()

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(args.out, dpi=120)
        print(f"Saved {args.out}")
    else:
        plt.show()


if __name__ == "__main__":
    main()
