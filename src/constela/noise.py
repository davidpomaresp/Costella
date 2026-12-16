"""Make clean clips sound like real recordings: noise and a phone-like filter.

SNR (signal-to-noise ratio) in decibels says how much louder the music is
than the noise:
    SNR = 10 * log10(power_signal / power_noise)
    20 dB -> music 100x more powerful than the noise (quiet room)
     0 dB -> same power (noisy bar)
    -5 dB -> noise ~3x more powerful than the music
"""

from __future__ import annotations

import numpy as np
from scipy.signal import butter, sosfilt

from constela import config


def power(x: np.ndarray) -> float:
    return float(np.mean(x**2))


def add_noise(
    signal: np.ndarray,
    snr_db: float,
    noise: np.ndarray | None = None,
    rng: np.random.Generator | None = None,
) -> np.ndarray:
    """Mix ``noise`` (white noise if None) into ``signal`` at the given SNR.

    The noise is scaled so that 10*log10(P_signal / P_noise) == snr_db.
    A noise array shorter than the signal is repeated.
    """
    rng = rng or np.random.default_rng()
    if noise is None:
        noise = rng.normal(0.0, 1.0, len(signal))
    else:
        noise = np.resize(noise, len(signal))  # repeat / crop to the same length
    p_signal, p_noise = power(signal), power(noise)
    if p_signal == 0 or p_noise == 0:
        return signal.copy()
    target_noise_power = p_signal / 10 ** (snr_db / 10)
    return signal + noise * np.sqrt(target_noise_power / p_noise)


def phone_filter(signal: np.ndarray, sr: int = config.SAMPLE_RATE, low: float = 300.0, high: float = 3400.0) -> np.ndarray:
    """Keep only 300-3400 Hz, roughly what a cheap phone microphone captures."""
    sos = butter(4, [low, high], btype="bandpass", fs=sr, output="sos")
    return sosfilt(sos, signal)
