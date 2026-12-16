"""Spectrogram: how the frequencies of a signal change over time.

KEY PART - written by david. Do not use scipy.signal.spectrogram / stft or
matplotlib's specgram here: the goal is to build it by hand with NumPy.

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
    # TODO(david): implement.
    #   1. Validate the arguments (see "Raises").
    #   2. Work out how many complete frames fit (write the formula on paper first).
    #   3. Build the 2-D array. A Python loop is fine for a first version;
    #      later you can try to do it without a loop.
    raise NotImplementedError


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
    # TODO(david): implement AFTER frame_signal passes its tests.
    #   Useful NumPy functions: np.hanning, np.fft.rfft, np.fft.rfftfreq, np.abs.
    #   Careful with the orientation of the output matrix.
    raise NotImplementedError
