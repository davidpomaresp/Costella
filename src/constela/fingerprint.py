"""The full pipeline from samples to fingerprints, in one call."""

from __future__ import annotations

import numpy as np

from constela import config
from constela.hashing import generate_hashes
from constela.peaks import find_peaks
from constela.spectrogram import compute_spectrogram


def fingerprint(samples: np.ndarray, sample_rate: int = config.SAMPLE_RATE) -> np.ndarray:
    """samples -> spectrogram -> peaks -> (hash, anchor_frame) array."""
    if len(samples) < config.FRAME_SIZE:
        return np.empty((0, 2), dtype=np.int64)
    _, _, mags = compute_spectrogram(samples, sample_rate, config.FRAME_SIZE, config.HOP_SIZE)
    return generate_hashes(find_peaks(mags))


def frames_to_seconds(frames: float) -> float:
    return frames * config.HOP_SIZE / config.SAMPLE_RATE
