"""Spectrogram: how the frequencies of a signal change over time.

Built by hand with NumPy (no scipy.signal.spectrogram / stft) so that every
step is visible and easy to explain.

Pipeline:
    samples --frame_signal--> frames --window + FFT--> magnitude matrix
"""

from __future__ import annotations

import numpy as np

DEFAULT_FRAME_SIZE = 2048  # samples per frame (~186 ms at 11025 Hz)
DEFAULT_HOP_SIZE = 512     # samples between frame starts (75 % overlap)


def frame_signal(samples: np.ndarray, frame_size: int, hop_size: int) -> np.ndarray:
    """Cut a 1-D signal into overlapping frames.

    Frame ``i`` contains ``samples[i * hop_size : i * hop_size + frame_size]``.
    Only complete frames are returned: if the last piece is shorter than
    ``frame_size`` it is dropped (no padding).

    Example:
        >>> frame_signal(np.arange(10), frame_size=4, hop_size=2)
        array([[0, 1, 2, 3],
               [2, 3, 4, 5],
               [4, 5, 6, 7],
               [6, 7, 8, 9]])

    Args:
        samples: 1-D array of audio samples.
        frame_size: Number of samples in each frame (> 0).
        hop_size: Distance in samples between the start of two frames (> 0).

    Returns:
        2-D array of shape ``(n_frames, frame_size)`` with the same dtype as
        ``samples``.

    Raises:
        ValueError: if ``frame_size`` or ``hop_size`` is not positive, or if
            the signal is shorter than one frame.
    """
    if frame_size <= 0 or hop_size <= 0:
        raise ValueError("frame_size and hop_size must be positive")
    if len(samples) < frame_size:
        raise ValueError(f"signal has {len(samples)} samples, shorter than one frame ({frame_size})")

    # The last frame must start at or before len - frame_size, so the starts
    # are 0, hop, 2*hop, ... up to that limit.
    n_frames = 1 + (len(samples) - frame_size) // hop_size

    # sliding_window_view gives every window starting at 0, 1, 2, ... as a
    # view (no data copied); taking every hop-th row keeps the ones we want.
    windows = np.lib.stride_tricks.sliding_window_view(samples, frame_size)
    return windows[::hop_size][:n_frames].copy()


def compute_spectrogram(
    samples: np.ndarray,
    sample_rate: int,
    frame_size: int = DEFAULT_FRAME_SIZE,
    hop_size: int = DEFAULT_HOP_SIZE,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Compute the magnitude spectrogram of a signal (Short-Time Fourier Transform).

    Steps: cut the signal into frames (use ``frame_signal``), multiply each
    frame by a Hann window, take the real FFT of each frame and keep the
    magnitude (absolute value).

    Args:
        samples: 1-D float array of audio samples.
        sample_rate: Samples per second (Hz).
        frame_size: Samples per frame.
        hop_size: Samples between consecutive frames.

    Returns:
        (freqs, times, magnitudes):
            freqs: shape ``(frame_size // 2 + 1,)``, frequency in Hz of each row.
            times: shape ``(n_frames,)``, time in seconds of the START of each frame.
            magnitudes: shape ``(frame_size // 2 + 1, n_frames)``, non-negative.
                Row = frequency, column = time (so it can be drawn as an image).
    """
    frames = frame_signal(np.asarray(samples, dtype=np.float64), frame_size, hop_size)

    # Hann window: fades each frame in and out so its edges don't create
    # fake high frequencies ("spectral leakage").
    windowed = frames * np.hanning(frame_size)

    # Real FFT of every frame (one row per frame). For real input the
    # negative frequencies mirror the positive ones, so rfft keeps only
    # frame_size // 2 + 1 bins: from 0 Hz to sample_rate / 2 (Nyquist).
    spectrum = np.fft.rfft(windowed, axis=1)
    magnitudes = np.abs(spectrum).T  # transpose: rows = frequency, columns = time

    freqs = np.fft.rfftfreq(frame_size, d=1.0 / sample_rate)
    times = np.arange(frames.shape[0]) * hop_size / sample_rate
    return freqs, times, magnitudes
