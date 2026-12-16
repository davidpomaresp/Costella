"""Synthetic "songs" for tests: random melodies with harmonics.

They are not music, but they have what matters for fingerprinting: notes
that start and stop, several frequencies at once, and a structure that is
unique to each seed. Tests use them so they never need real audio files.
"""

from __future__ import annotations

import numpy as np

from constela import config


def random_song(seed: int, seconds: float = 30.0, sr: int = config.SAMPLE_RATE) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(seconds * sr)
    out = np.zeros(n)
    t = 0
    while t < n:
        dur = int(rng.uniform(0.1, 0.5) * sr)
        for _ in range(rng.integers(1, 4)):           # 1-3 simultaneous notes
            f0 = 110 * 2 ** (rng.integers(0, 48) / 12)  # A2 .. ~A6
            tt = np.arange(min(dur, n - t)) / sr
            env = np.exp(-3 * tt)                    # plucked-like decay
            note = sum(np.sin(2 * np.pi * f0 * k * tt) / k for k in (1, 2, 3) if f0 * k < sr / 2)
            out[t : t + len(tt)] += 0.3 * env * note
        t += dur
    return out / (np.max(np.abs(out)) + 1e-12)
