import numpy as np
import pytest

from constela import config, db
from constela.fingerprint import fingerprint
from constela.recognizer import decide, recognize
from constela.synth import random_song

SR = config.SAMPLE_RATE


@pytest.fixture(scope="module")
def conn():
    c = db.connect(":memory:")
    for seed in range(5):
        song = random_song(seed, seconds=40)
        db.add_song(c, f"song{seed}.wav", f"Song {seed}", "Synth", "CC0", "local", 40.0, fingerprint(song))
    db.create_index(c)
    return c


def test_songs_and_fingerprints_are_stored(conn):
    assert db.count_songs(conn) == 5
    assert db.count_fingerprints(conn) == sum(s.n_hashes for s in db.list_songs(conn))
    assert db.has_index(conn)


def test_duplicate_file_name_is_rejected(conn):
    with pytest.raises(Exception):
        db.add_song(conn, "song0.wav", "x", "x", "x", "x", 1.0, np.empty((0, 2)))
    assert db.count_songs(conn) == 5  # transaction rolled back


@pytest.mark.parametrize("seed,start_s", [(0, 3.0), (2, 17.3), (4, 30.1)])
def test_recognizes_clean_clip_and_its_position(conn, seed, start_s):
    song = random_song(seed, seconds=40)
    clip = song[int(start_s * SR) : int((start_s + 5) * SR)]
    result = recognize(conn, clip)
    assert result.known
    assert result.song.file_name == f"song{seed}.wav"
    assert abs(result.offset_s - start_s) < 0.1


def test_recognizes_noisy_clip(conn):
    song = random_song(1, seconds=40)
    clip = song[10 * SR : 18 * SR]
    rng = np.random.default_rng(0)
    noisy = clip + rng.normal(0, np.std(clip) / np.sqrt(10 ** (5 / 10)), len(clip))  # SNR 5 dB
    result = recognize(conn, noisy)
    assert result.known and result.song.file_name == "song1.wav"


def test_unknown_song_is_unknown(conn):
    other = random_song(999, seconds=10)
    assert not recognize(conn, other).known


def test_white_noise_is_unknown(conn):
    noise = np.random.default_rng(3).normal(0, 0.3, 8 * SR)
    assert not recognize(conn, noise).known


def test_index_can_be_dropped_and_results_are_the_same(conn):
    clip = random_song(3, seconds=40)[5 * SR : 10 * SR]
    with_index = recognize(conn, clip)
    db.drop_index(conn)
    try:
        without_index = recognize(conn, clip)
    finally:
        db.create_index(conn)
    assert with_index.song.id == without_index.song.id
    assert with_index.score == without_index.score


def test_decide_rules():
    assert decide([]) == (None, 0, 0, 0)
    assert decide([(1, 10, 50), (2, 4, 5)])[0] == 1          # clear winner
    assert decide([(1, 10, 3)])[0] is None                    # too few matches
    assert decide([(1, 10, 20), (2, 4, 15)])[0] is None       # too close to 2nd
    assert decide([(1, 10, 20), (1, 11, 15), (2, 0, 3)])[0] == 1  # 2nd row same song: ignored
