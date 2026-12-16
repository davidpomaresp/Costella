import numpy as np
import pytest

from constela.spectrogram import compute_spectrogram, frame_signal

# ---------------------------------------------------------------- frame_signal


def test_frame_signal_docstring_example():
    frames = frame_signal(np.arange(10), frame_size=4, hop_size=2)
    expected = np.array([[0, 1, 2, 3], [2, 3, 4, 5], [4, 5, 6, 7], [6, 7, 8, 9]])
    assert np.array_equal(frames, expected)


def test_frame_signal_drops_incomplete_last_frame():
    frames = frame_signal(np.arange(11), frame_size=4, hop_size=3)
    # starts at 0, 3, 6 -> [6..9]; a frame starting at 9 would need index 12
    assert frames.shape == (3, 4)
    assert np.array_equal(frames[-1], [6, 7, 8, 9])


def test_frame_signal_no_overlap():
    frames = frame_signal(np.arange(8), frame_size=4, hop_size=4)
    assert np.array_equal(frames, [[0, 1, 2, 3], [4, 5, 6, 7]])


def test_frame_signal_hop_bigger_than_frame_skips_samples():
    frames = frame_signal(np.arange(10), frame_size=2, hop_size=5)
    assert np.array_equal(frames, [[0, 1], [5, 6]])


def test_frame_signal_exactly_one_frame():
    frames = frame_signal(np.arange(5), frame_size=5, hop_size=2)
    assert frames.shape == (1, 5)


def test_frame_signal_keeps_dtype():
    x = np.linspace(-1, 1, 100)
    assert frame_signal(x, 10, 5).dtype == x.dtype


@pytest.mark.parametrize("frame_size,hop_size", [(0, 1), (-4, 2), (4, 0), (4, -1)])
def test_frame_signal_rejects_non_positive_sizes(frame_size, hop_size):
    with pytest.raises(ValueError):
        frame_signal(np.arange(10), frame_size, hop_size)


def test_frame_signal_rejects_too_short_signal():
    with pytest.raises(ValueError):
        frame_signal(np.arange(3), frame_size=4, hop_size=1)


# ---------------------------------------------------------- compute_spectrogram

SR = 8000


def sine(freq, seconds=1.0, sr=SR, amp=0.5):
    t = np.arange(int(seconds * sr)) / sr
    return amp * np.sin(2 * np.pi * freq * t)


def test_spectrogram_shapes():
    freqs, times, mags = compute_spectrogram(sine(1000), SR, frame_size=1024, hop_size=256)
    n_frames = 1 + (SR - 1024) // 256
    assert freqs.shape == (513,)
    assert times.shape == (n_frames,)
    assert mags.shape == (513, n_frames)


def test_spectrogram_axes_values():
    freqs, times, _ = compute_spectrogram(sine(1000), SR, frame_size=1024, hop_size=256)
    assert freqs[0] == 0 and freqs[-1] == pytest.approx(SR / 2)
    assert times[0] == 0
    assert np.allclose(np.diff(times), 256 / SR)


def test_spectrogram_pure_tone_peak_at_right_frequency():
    freqs, _, mags = compute_spectrogram(sine(1000), SR, frame_size=1024, hop_size=256)
    peak_bins = mags.argmax(axis=0)  # loudest frequency in every frame
    resolution = SR / 1024
    assert np.all(np.abs(freqs[peak_bins] - 1000) <= resolution)


def test_spectrogram_two_tones():
    signal = sine(500) + sine(2000)
    freqs, _, mags = compute_spectrogram(signal, SR, frame_size=1024, hop_size=256)
    column = mags[:, 0]
    top_two = np.sort(freqs[np.argsort(column)[-2:]])
    resolution = SR / 1024
    assert abs(top_two[0] - 500) <= resolution
    assert abs(top_two[1] - 2000) <= resolution


def test_spectrogram_tone_that_changes_over_time():
    signal = np.concatenate([sine(500), sine(3000)])  # 1 s at 500 Hz, then 1 s at 3 kHz
    freqs, times, mags = compute_spectrogram(signal, SR, frame_size=1024, hop_size=256)
    peaks = freqs[mags.argmax(axis=0)]
    assert abs(peaks[times < 0.8].mean() - 500) < 20
    assert abs(peaks[times > 1.2].mean() - 3000) < 20


def test_spectrogram_silence_is_zero_and_non_negative():
    _, _, mags = compute_spectrogram(np.zeros(SR), SR, frame_size=512, hop_size=128)
    assert np.all(mags == 0)
    _, _, mags = compute_spectrogram(sine(700), SR, frame_size=512, hop_size=128)
    assert np.all(mags >= 0)


def test_spectrogram_uses_a_window():
    # A tone that does NOT fall exactly on an FFT bin "leaks" energy to far
    # away bins. A Hann window keeps that leakage very low; no window does not.
    freqs, _, mags = compute_spectrogram(sine(1003.3), SR, frame_size=1024, hop_size=256)
    column = mags[:, 0]
    far_away = np.abs(freqs - 1003.3) > 500
    assert column[far_away].max() < 1e-3 * column.max()
