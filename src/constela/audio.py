"""Loading audio files into NumPy arrays.

Reads WAV, FLAC, OGG and MP3 (through the ``soundfile`` library, which only
decodes audio, nothing else) and normalises it so the rest of the pipeline
always receives the same thing: a 1-D float array in [-1.0, 1.0] at a known sample rate.
"""

from __future__ import annotations

import io
from math import gcd
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

# Fingerprinting does not need high frequencies (most useful peaks are below
# ~5 kHz), so we downsample to 11025 Hz: 4x less data than 44.1 kHz.
from constela.config import SAMPLE_RATE as DEFAULT_SAMPLE_RATE


def to_float(samples: np.ndarray) -> np.ndarray:
    """Convert integer PCM samples to float64 in [-1.0, 1.0].

    WAV files usually store int16 (range -32768..32767). Dividing by the
    maximum magnitude of the type maps every format to the same range.
    """
    if np.issubdtype(samples.dtype, np.floating):
        return samples.astype(np.float64)
    if samples.dtype == np.uint8:  # 8-bit WAV is unsigned, centred on 128
        return (samples.astype(np.float64) - 128.0) / 128.0
    max_value = float(np.iinfo(samples.dtype).max) + 1.0
    return samples.astype(np.float64) / max_value


def to_mono(samples: np.ndarray) -> np.ndarray:
    """Average all channels into one. Shape (n,) or (n, channels) -> (n,)."""
    if samples.ndim == 1:
        return samples
    return samples.mean(axis=1)


def resample(samples: np.ndarray, rate_in: int, rate_out: int) -> np.ndarray:
    """Change the sample rate using polyphase filtering (includes anti-aliasing)."""
    if rate_in == rate_out:
        return samples
    g = gcd(rate_in, rate_out)
    return resample_poly(samples, rate_out // g, rate_in // g)


def load_audio_bytes(data: bytes, target_rate: int | None = DEFAULT_SAMPLE_RATE) -> tuple[np.ndarray, int]:
    """Same as load_audio, but from bytes in memory (e.g. an uploaded file)."""
    return load_audio(io.BytesIO(data), target_rate)


def load_audio(path: str | Path | io.BytesIO, target_rate: int | None = DEFAULT_SAMPLE_RATE) -> tuple[np.ndarray, int]:
    """Load an audio file as mono float samples.

    Args:
        path: Path to a .wav / .flac / .ogg / .mp3 file.
        target_rate: Sample rate to convert to. ``None`` keeps the original.

    Returns:
        (samples, sample_rate): 1-D float64 array in [-1, 1] and its rate in Hz.
    """
    source = path if isinstance(path, io.BytesIO) else str(path)
    data, rate = sf.read(source, dtype="float64", always_2d=False)
    samples = to_mono(to_float(data))
    if target_rate is not None:
        samples = resample(samples, rate, target_rate)
        rate = target_rate
    return samples, rate
