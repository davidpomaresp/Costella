import numpy as np
from scipy.io import wavfile

from constela.audio import load_audio, to_float, to_mono


def test_to_float_int16_range():
    x = np.array([-32768, 0, 32767], dtype=np.int16)
    y = to_float(x)
    assert y.dtype == np.float64
    assert y[0] == -1.0 and y[1] == 0.0 and y[2] < 1.0


def test_to_mono_averages_channels():
    stereo = np.array([[1.0, -1.0], [0.5, 0.5]])
    assert np.allclose(to_mono(stereo), [0.0, 0.5])


def test_load_audio_roundtrip(tmp_path):
    rate = 22050
    t = np.arange(rate) / rate  # 1 second
    tone = (0.5 * np.sin(2 * np.pi * 440 * t) * 32767).astype(np.int16)
    path = tmp_path / "tone.wav"
    wavfile.write(path, rate, np.column_stack([tone, tone]))  # stereo

    samples, sr = load_audio(path, target_rate=11025)

    assert sr == 11025
    assert samples.ndim == 1
    assert abs(len(samples) - 11025) <= 1
    assert np.max(np.abs(samples)) <= 1.0
