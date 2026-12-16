"""Evaluate Constela: accuracy, false positives and search time.

Experiments (each clip is cut from a random position of a song):
  1. accuracy vs noise level (SNR) - white noise, background music, phone filter + noise
  2. accuracy vs seconds recorded
  3. accuracy and search time vs number of songs in the database
  4. "unknown" songs: clips of songs that are NOT in the database (holdout).
     Any answer other than "I don't know" is a false positive.
  5. score of correct matches vs score of unknown clips (justifies the threshold)

Results go to results/*.csv and the charts to docs/img/eval_*.png.

Usage:
    python scripts/evaluate.py                    # real songs: catalog split=db / split=holdout
    python scripts/evaluate.py --synthetic 100    # synthetic songs, to test the pipeline
    python scripts/evaluate.py --clips 2          # clips per song and condition (default 1)
"""

from __future__ import annotations

import argparse
import csv
import time
from dataclasses import dataclass, field

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

import _setup_path  # noqa: F401,E402
from _setup_path import ROOT  # noqa: E402

from constela import config, db  # noqa: E402
from constela.audio import load_audio  # noqa: E402
from constela.fingerprint import fingerprint  # noqa: E402
from constela.noise import add_noise, phone_filter  # noqa: E402
from constela.recognizer import recognize  # noqa: E402
from constela.synth import random_song  # noqa: E402

SR = config.SAMPLE_RATE
CLIP_MAX_S = 12  # longest clip we test; we keep only this much audio per clip in memory
RESULTS = ROOT / "results"
IMG = ROOT / "docs" / "img"


@dataclass
class Track:
    name: str
    title: str
    hashes: np.ndarray
    clips: list[tuple[float, np.ndarray]] = field(default_factory=list)  # (start_s, audio)


def cut_clips(samples: np.ndarray, n: int, rng: np.random.Generator) -> list[tuple[float, np.ndarray]]:
    length = CLIP_MAX_S * SR
    if len(samples) <= length:
        return [(0.0, samples)] * n
    starts = rng.integers(0, len(samples) - length, size=n)
    return [(s / SR, samples[s : s + length].astype(np.float32)) for s in starts]


def load_tracks(args, rng) -> tuple[list[Track], list[Track]]:
    """Returns (tracks in the database, holdout tracks)."""
    known, holdout = [], []
    if args.synthetic:
        for i in range(args.synthetic + args.holdout):
            audio = random_song(10_000 + i, seconds=120)
            t = Track(f"synthetic_{i}", f"Synthetic {i}", fingerprint(audio), cut_clips(audio, args.clips, rng))
            (known if i < args.synthetic else holdout).append(t)
        return known, holdout

    with open(ROOT / "catalog" / "songs.csv", newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for i, row in enumerate(rows):
        path = ROOT / "music" / row["file_name"]
        if not path.exists():
            continue
        audio, _ = load_audio(path)
        is_holdout = row.get("split", "db").strip() == "holdout"
        t = Track(row["file_name"], row["title"], np.empty((0, 2)) if is_holdout else fingerprint(audio),
                  cut_clips(audio, args.clips, rng))
        (holdout if is_holdout else known).append(t)
        print(f"  loaded {i + 1}/{len(rows)}: {row['title']}", end="\r")
    print()
    return known, holdout


def build_db(tracks: list[Track]):
    conn = db.connect(":memory:")
    for t in tracks:
        db.add_song(conn, t.name, t.title, "-", "-", "-", 0.0, t.hashes)
    db.create_index(conn)
    return conn


def prepare(clip: np.ndarray, seconds: float, condition: str, snr: float | None, noise_bank, rng) -> np.ndarray:
    x = clip[: int(seconds * SR)].astype(np.float64)
    if condition == "phone":
        x = phone_filter(x)
    if snr is None:
        return x
    if condition == "music":
        noise = noise_bank[rng.integers(len(noise_bank))][: len(x)]
        return add_noise(x, snr, noise=noise, rng=rng)
    return add_noise(x, snr, rng=rng)


def run(conn, tracks, seconds, condition, snr, noise_bank, rng, expect_known=True):
    """Returns dict with correct / wrong / unknown counts, scores and times."""
    out = {"correct": 0, "wrong": 0, "unknown": 0, "times": [], "scores": []}
    for t in tracks:
        for start_s, clip in t.clips:
            res = recognize(conn, prepare(clip, seconds, condition, snr, noise_bank, rng))
            out["times"].append(res.search_ms)
            out["scores"].append(res.score)
            if not res.known:
                out["unknown"] += 1
            elif expect_known and res.song.file_name == t.name:
                out["correct"] += 1
            else:
                out["wrong"] += 1
    out["n"] = out["correct"] + out["wrong"] + out["unknown"]
    return out


def save_csv(name: str, header: list[str], rows: list[list]) -> None:
    RESULTS.mkdir(exist_ok=True)
    with open(RESULTS / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def pct(x, n):
    return 100.0 * x / n if n else 0.0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--synthetic", type=int, default=0)
    parser.add_argument("--holdout", type=int, default=20, help="synthetic mode: songs left out of the DB")
    parser.add_argument("--clips", type=int, default=1, help="clips per song and condition")
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    rng = np.random.default_rng(args.seed)
    IMG.mkdir(parents=True, exist_ok=True)
    label = "synthetic songs" if args.synthetic else "real songs"

    print("Loading and fingerprinting songs...")
    known, holdout = load_tracks(args, rng)
    print(f"{len(known)} songs in the database, {len(holdout)} holdout songs")
    noise_bank = [c for t in holdout for _, c in t.clips] or [c for t in known[:10] for _, c in t.clips]
    conn = build_db(known)
    t0 = time.time()

    # 1. accuracy vs SNR ---------------------------------------------------
    snrs = [None, 15, 10, 5, 0, -5, -10]
    rows = []
    for cond in ["white", "music", "phone"]:
        for snr in snrs:
            r = run(conn, known, 5, cond, snr, noise_bank, rng)
            rows.append([cond, "clean" if snr is None else snr, r["n"], pct(r["correct"], r["n"]),
                         pct(r["wrong"], r["n"]), pct(r["unknown"], r["n"])])
            print(f"  SNR {cond:5s} {str(snr):5s}: {rows[-1][3]:5.1f}% correct, {rows[-1][4]:4.1f}% wrong")
    save_csv("accuracy_vs_snr", ["noise", "snr_db", "clips", "correct_pct", "wrong_pct", "unknown_pct"], rows)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    xs = [20] + snrs[1:]  # draw "clean" at 20 dB
    for cond, name in [("white", "white noise"), ("music", "background music"), ("phone", "phone filter + white noise")]:
        ax.plot(xs, [r[3] for r in rows if r[0] == cond], marker="o", label=name)
    ax.set_xticks(xs, ["clean"] + [str(s) for s in snrs[1:]])
    ax.invert_xaxis()
    ax.set(xlabel="SNR (dB)  -> more noise", ylabel="correct (%)", ylim=(0, 102),
           title=f"Accuracy vs noise (5 s clips, {len(known)} {label})")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(IMG / "eval_accuracy_vs_snr.png", dpi=110)

    # 2. accuracy vs seconds -----------------------------------------------
    secs = [1, 2, 3, 5, 8, 12]
    rows = []
    for snr in [None, 0]:
        for s in secs:
            r = run(conn, known, s, "white", snr, noise_bank, rng)
            rows.append(["clean" if snr is None else snr, s, r["n"], pct(r["correct"], r["n"]), pct(r["wrong"], r["n"])])
    save_csv("accuracy_vs_seconds", ["snr_db", "seconds", "clips", "correct_pct", "wrong_pct"], rows)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    for snr, name in [("clean", "clean"), (0, "white noise, SNR 0 dB")]:
        ax.plot(secs, [r[3] for r in rows if r[0] == snr], marker="o", label=name)
    ax.set(xlabel="seconds recorded", ylabel="correct (%)", ylim=(0, 102),
           title=f"Accuracy vs clip length ({len(known)} {label})")
    ax.grid(alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(IMG / "eval_accuracy_vs_seconds.png", dpi=110)

    # 3. number of songs ---------------------------------------------------
    sizes = sorted({n for n in [10, 25, 50, 100, 200, 400, len(known)] if n <= len(known)})
    rows = []
    for n in sizes:
        sub = build_db(known[:n])
        r = run(sub, known[:n], 5, "white", 5, noise_bank, rng)
        fps = db.count_fingerprints(sub)
        rows.append([n, fps, pct(r["correct"], r["n"]), float(np.median(r["times"]))])
        print(f"  {n:4d} songs ({fps:,} hashes): {rows[-1][2]:5.1f}% correct, {rows[-1][3]:.1f} ms")
    save_csv("scaling", ["songs", "fingerprints", "correct_pct", "median_search_ms"], rows)
    fig, ax1 = plt.subplots(figsize=(7, 4.5))
    ax1.plot([r[0] for r in rows], [r[3] for r in rows], marker="o", color="tab:blue")
    ax1.set(xlabel="songs in the database", ylabel="median search time (ms)",
            title=f"Search time vs database size (5 s clips, SNR 5 dB, {label})")
    ax2 = ax1.twinx()
    ax2.plot([r[0] for r in rows], [r[2] for r in rows], marker="s", color="tab:green", linestyle="--")
    ax2.set_ylabel("correct (%)", color="tab:green")
    ax2.set_ylim(0, 102)
    ax1.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(IMG / "eval_scaling.png", dpi=110)

    # 4 + 5. unknown songs and score distributions ------------------------
    rows = []
    known_scores, unknown_scores = [], []
    for snr in [None, 10, 0]:
        k = run(conn, known, 5, "white", snr, noise_bank, rng)
        u = run(conn, holdout, 5, "white", snr, noise_bank, rng, expect_known=False)
        known_scores += k["scores"]
        unknown_scores += u["scores"]
        rows.append(["clean" if snr is None else snr, k["n"], pct(k["correct"], k["n"]), pct(k["wrong"], k["n"]),
                     u["n"], pct(u["wrong"], u["n"])])
        print(f"  unknown test SNR {str(snr):5s}: false positives {rows[-1][5]:.1f}% of {u['n']} holdout clips")
    save_csv("unknown_songs", ["snr_db", "known_clips", "known_correct_pct", "known_wrong_pct",
                               "holdout_clips", "holdout_false_positive_pct"], rows)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    top = max(known_scores + unknown_scores + [config.MIN_MATCH_SCORE]) + 1
    bins = np.unique(np.geomspace(1, top, 40).astype(int))
    ax.hist(known_scores, bins=bins, alpha=0.6, label="songs in the database")
    ax.hist(unknown_scores, bins=bins, alpha=0.6, label="songs NOT in the database")
    ax.axvline(config.MIN_MATCH_SCORE, color="k", linestyle="--", label=f"threshold = {config.MIN_MATCH_SCORE}")
    ax.set_xscale("log")
    ax.set(xlabel="best score (aligned hashes)", ylabel="clips", title="Why the threshold works")
    ax.legend()
    fig.tight_layout()
    fig.savefig(IMG / "eval_scores.png", dpi=110)

    print(f"\nDone in {time.time() - t0:.0f} s. CSVs in results/, charts in docs/img/")


if __name__ == "__main__":
    main()
