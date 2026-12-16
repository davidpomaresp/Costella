import numpy as np
import pytest

from constela.noise import add_noise, phone_filter, power
from constela.spectrogram import compute_spectrogram


@pytest.mark.parametrize("snr", [20, 5, 0, -5])
def test_add_noise_hits_the_requested_snr(snr):
    rng = np.random.default_rng(0)
    clean = np.sin(np.linspace(0, 400 * np.pi, 20000))
    noisy = add_noise(clean, snr, rng=rng)
    measured = 10 * np.log10(power(clean) / power(noisy - clean))
    assert measured == pytest.approx(snr, abs=0.01)


def test_add_noise_with_custom_shorter_noise():
    clean = np.ones(1000)
    noisy = add_noise(clean, 0, noise=np.array([1.0, -1.0]))
    assert len(noisy) == 1000
    assert power(noisy - clean) == pytest.approx(power(clean))


def test_phone_filter_removes_low_and_high_frequencies():
    sr = 11025
    t = np.arange(2 * sr) / sr
    x = np.sin(2 * np.pi * 100 * t) + np.sin(2 * np.pi * 1000 * t) + np.sin(2 * np.pi * 5000 * t)
    freqs, _, mags = compute_spectrogram(phone_filter(x, sr), sr)
    col = mags[:, -1]
    level = lambda f: col[np.argmin(np.abs(freqs - f))]
    assert level(100) < 0.05 * level(1000)
    assert level(5000) < 0.05 * level(1000)
