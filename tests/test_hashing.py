import numpy as np

from constela.hashing import generate_hashes, pack_hash, unpack_hash


def test_pack_unpack_roundtrip():
    for f1, f2, dt in [(0, 0, 1), (1023, 1023, 63), (100, 120, 3)]:
        assert unpack_hash(pack_hash(f1, f2, dt)) == (f1, f2, dt)


def test_docstring_example():
    peaks = np.array([[0, 100], [3, 120], [5, 90]])
    got = {(unpack_hash(int(h)), int(o)) for h, o in generate_hashes(peaks, fan_out=2)}
    assert got == {((100, 120, 3), 0), ((100, 90, 5), 0), ((120, 90, 2), 3)}


def test_fan_out_limits_pairs_per_anchor():
    peaks = np.array([[i, 100] for i in range(30)])
    hashes = generate_hashes(peaks, fan_out=5, max_dt=63)
    anchors, counts = np.unique(hashes[:, 1], return_counts=True)
    assert counts.max() == 5


def test_target_zone_limits():
    peaks = np.array([[0, 100], [0, 300], [70, 100], [10, 500]])
    # same-time peak (dt=0), too late (dt=70) and too far in frequency (df=400): no pairs from anchor 0/100
    hashes = generate_hashes(peaks, max_dt=63, max_df=200, min_dt=1)
    anchors = {(int(o), unpack_hash(int(h))[0]) for h, o in hashes}
    assert (0, 100) not in anchors


def test_hashes_do_not_depend_on_start_time():
    peaks = np.array([[0, 100], [3, 120], [5, 90], [9, 300]])
    shifted = peaks + np.array([1000, 0])
    a, b = generate_hashes(peaks), generate_hashes(shifted)
    assert np.array_equal(a[:, 0], b[:, 0])
    assert np.array_equal(a[:, 1] + 1000, b[:, 1])


def test_empty():
    assert generate_hashes(np.empty((0, 2), dtype=np.int64)).shape == (0, 2)
