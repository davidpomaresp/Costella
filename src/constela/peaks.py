"""Peak picking: turn a spectrogram into a sparse "constellation map".

A peak is a (time, frequency) point that is louder than everything around it.
Peaks are what we keep from the audio because they survive noise, volume
changes and bad microphones much better than the full spectrogram does:
noise raises the floor, but the loudest points usually stay the loudest.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import maximum_filter

from constela import config


def find_peaks(
    magnitudes: np.ndarray,
    neighborhood_freq: int = config.PEAK_NEIGHBORHOOD_FREQ,
    neighborhood_time: int = config.PEAK_NEIGHBORHOOD_TIME,
    min_db_above_median: float = config.PEAK_MIN_DB_ABOVE_MEDIAN,
    min_freq_bin: int = config.MIN_FREQ_BIN,
    max_freq_bin: int = config.MAX_FREQ_BIN,
) -> np.ndarray:
    """Find local maxima in a magnitude spectrogram.

    A point is a peak when:
      1. it is the maximum of the rectangle around it
         (+-neighborhood_freq bins, +-neighborhood_time frames), and
      2. it is at least ``min_db_above_median`` dB louder than the median of
         the whole spectrogram (so silence and flat noise produce no peaks), and
      3. its frequency bin is in [min_freq_bin, max_freq_bin].

    Example: in a spectrogram of a pure 1 kHz tone, every frame has its
    maximum at the 1 kHz bin, but only one point per ~0.9 s window wins
    condition 1, so we get a row of evenly spaced peaks on the 1 kHz line.

    Args:
        magnitudes: shape (n_freqs, n_frames), as returned by compute_spectrogram.

    Returns:
        Integer array of shape (n_peaks, 2) with columns (frame_index, freq_bin),
        sorted by time and then by frequency.
    """
    db = 20 * np.log10(magnitudes + 1e-10)

    # maximum_filter replaces each point by the max of its neighborhood.
    # Where the original equals that max, the point is a local maximum.
    size = (2 * neighborhood_freq + 1, 2 * neighborhood_time + 1)
    local_max = maximum_filter(db, size=size, mode="constant", cval=-np.inf)
    is_peak = db == local_max

    is_peak &= db > np.median(db) + min_db_above_median

    is_peak[:min_freq_bin, :] = False
    is_peak[max_freq_bin + 1 :, :] = False

    freq_bins, frames = np.nonzero(is_peak)
    peaks = np.column_stack([frames, freq_bins]).astype(np.int64)
    order = np.lexsort((peaks[:, 1], peaks[:, 0]))  # by time, then frequency
    return peaks[order]
