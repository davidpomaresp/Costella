import io

import numpy as np
import pytest
import soundfile as sf
from fastapi.testclient import TestClient

from constela import config, db
from constela.fingerprint import fingerprint
from constela.synth import random_song

SR = config.SAMPLE_RATE


@pytest.fixture(scope="module")
def client(tmp_path_factory, monkeypatch_module):
    path = tmp_path_factory.mktemp("db") / "test.db"
    conn = db.connect(path)
    for seed in range(3):
        db.add_song(conn, f"s{seed}.wav", f"Song {seed}", "Synth", "CC0", "https://example.org", 30.0,
                    fingerprint(random_song(seed, 30)))
    db.create_index(conn)
    conn.close()
    import web.app as app_module
    monkeypatch_module.setattr(app_module, "DB_PATH", str(path))
    return TestClient(app_module.app)


@pytest.fixture(scope="module")
def monkeypatch_module():
    mp = pytest.MonkeyPatch()
    yield mp
    mp.undo()


def wav_bytes(samples, sr):
    buf = io.BytesIO()
    sf.write(buf, samples, sr, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def test_stats(client):
    assert client.get("/api/stats").json()["songs"] == 3


def test_recognize_upload_at_browser_sample_rate(client):
    from scipy.signal import resample_poly

    clip = random_song(1, 30)[8 * SR : 14 * SR]
    clip_48k = resample_poly(clip, 48000 // 75, SR // 75)  # like a browser recording
    r = client.post("/api/recognize", files={"file": ("rec.wav", wav_bytes(clip_48k * 0.9, 48000), "audio/wav")})
    body = r.json()
    assert r.status_code == 200
    assert body["known"] and body["song"]["title"] == "Song 1"
    assert abs(body["offset_s"] - 8) < 0.2


def test_unknown(client):
    noise = np.random.default_rng(0).normal(0, 0.2, 6 * SR)
    body = client.post("/api/recognize", files={"file": ("n.wav", wav_bytes(noise, SR), "audio/wav")}).json()
    assert body["known"] is False


def test_bad_input(client):
    assert client.post("/api/recognize", files={"file": ("x.wav", b"not audio", "audio/wav")}).status_code == 415
    assert client.post("/api/recognize", files={"file": ("x.wav", b"", "audio/wav")}).status_code == 400


def test_index_page(client):
    r = client.get("/")
    assert r.status_code == 200 and "Constela" in r.text
