"""Fingerprints: turn pairs of peaks into hashes.

One peak alone says little: "something at 440 Hz" happens in thousands of
songs. A *pair* of peaks - (f1, f2, time between them) - is far more specific,
and it does not depend on WHEN the recording started, only on the distance
between the two peaks. That is what makes it usable to search.

Each pair becomes one integer:
    hash = f1 << 16 | f2 << 6 | dt        (10 + 10 + 6 bits = 26 bits)
and we remember the time of the first peak (the "anchor") as the offset.
"""

from __future__ import annotations

import numpy as np

from constela import config

F_BITS = 10
DT_BITS = 6


def pack_hash(f1: int, f2: int, dt: int) -> int:
    """Pack (f1, f2, dt) into one integer. f1, f2 < 1024 and 0 < dt < 64."""
    return (f1 << (F_BITS + DT_BITS)) | (f2 << DT_BITS) | dt


def unpack_hash(h: int) -> tuple[int, int, int]:
    """Inverse of pack_hash."""
    dt = h & ((1 << DT_BITS) - 1)
    f2 = (h >> DT_BITS) & ((1 << F_BITS) - 1)
    f1 = h >> (F_BITS + DT_BITS)
    return f1, f2, dt


def generate_hashes(
    peaks: np.ndarray,
    fan_out: int = config.FAN_OUT,
    min_dt: int = config.TARGET_MIN_DT,
    max_dt: int = config.TARGET_MAX_DT,
    max_df: int = config.TARGET_MAX_DF,
) -> np.ndarray:
    """Pair every anchor peak with up to ``fan_out`` peaks in its target zone.

    The target zone of an anchor at (t, f) is every peak with
    ``t + min_dt <= t2 <= t + max_dt`` and ``|f2 - f| <= max_df``.
    The closest ones in time are taken first.

    Example: peaks [(0, 100), (3, 120), (5, 90)] with fan_out=2 give
    (100,120,dt=3)@0, (100,90,dt=5)@0 and (120,90,dt=2)@3.

    Args:
        peaks: (n, 2) int array of (frame, freq_bin) sorted by frame,
            as returned by find_peaks.

    Returns:
        (m, 2) int64 array of (hash, anchor_frame).
    """
    out: list[tuple[int, int]] = []
    n = len(peaks)
    for i in range(n):
        t1, f1 = int(peaks[i, 0]), int(peaks[i, 1])
        paired = 0
        for j in range(i + 1, n):  # peaks are sorted by time
            t2, f2 = int(peaks[j, 0]), int(peaks[j, 1])
            dt = t2 - t1
            if dt > max_dt:
                break  # every later peak is even further away
            if dt < min_dt or abs(f2 - f1) > max_df:
                continue
            out.append((pack_hash(f1, f2, dt), t1))
            paired += 1
            if paired == fan_out:
                break
    if not out:
        return np.empty((0, 2), dtype=np.int64)
    return np.array(out, dtype=np.int64)
