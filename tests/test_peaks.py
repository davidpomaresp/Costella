import numpy as np

from constela.peaks import find_peaks
from constela.spectrogram import compute_spectrogram


def test_single_bright_point_is_the_only_peak():
    mags = np.full((200, 100), 1e-3)
    mags[50, 40] = 10.0
    peaks = find_peaks(mags)
    assert peaks.tolist() == [[40, 50]]


def test_silence_has_no_peaks():
    assert len(find_peaks(np.zeros((200, 100)))) == 0


def test_flat_noise_floor_is_rejected():
    rng = np.random.default_rng(0)
    mags = rng.uniform(0.9, 1.1, size=(300, 200))  # < 1 dB variation
    assert len(find_peaks(mags)) == 0


def test_two_points_close_together_keep_only_the_louder():
    mags = np.full((200, 100), 1e-3)
    mags[50, 40] = 10.0
    mags[55, 42] = 5.0  # inside the neighbourhood of the first
    mags[150, 80] = 5.0  # far away: also a peak
    assert find_peaks(mags).tolist() == [[40, 50], [80, 150]]


def test_ignores_very_low_bins():
    mags = np.full((200, 100), 1e-3)
    mags[1, 40] = 10.0
    assert len(find_peaks(mags)) == 0


def test_pure_tone_peaks_are_on_its_frequency():
    sr = 11025
    t = np.arange(5 * sr) / sr
    freqs, _, mags = compute_spectrogram(np.sin(2 * np.pi * 1000 * t), sr)
    peaks = find_peaks(mags)
    assert len(peaks) > 0
    assert np.all(np.abs(freqs[peaks[:, 1]] - 1000) < 10)


def test_sorted_by_time():
    rng = np.random.default_rng(1)
    peaks = find_peaks(rng.exponential(size=(500, 300)) ** 4)
    assert np.all(np.diff(peaks[:, 0]) >= 0)
