# Constela

Hold up your phone, record a few seconds of a song, and get its name back.
That's what Shazam does, and Constela is my attempt to build the same idea
from scratch to understand how it really works.

No ready-made recognition libraries: just Python, NumPy, a bit of signal
processing and a SQLite database with hand-written SQL.

> **Status:** the whole pipeline works end to end (spectrogram, fingerprints,
> search, noise tests, web page). Next up: evaluating it on 200+ real
> free-licensed songs and publishing the demo. Roadmap in [PLAN.md](PLAN.md).

## How it works

![Spectrogram with its peaks](docs/img/constellation.png)

1. **Listen.** A song is a long list of numbers (audio samples). I convert
   everything to mono at 11,025 samples per second: enough for music
   recognition and 4x less data than CD quality.
2. **See.** I cut the audio into overlapping slices of 186 ms, run an FFT on
   each one and stack the results: that's a *spectrogram*, a picture of which
   frequencies are playing at every moment.
3. **Pick the stars.** I keep only the points that are louder than everything
   around them (the crosses in the picture). These peaks form a
   "constellation" (hence the name), and they survive noise well: noise
   raises the background, but the loudest points usually stay the loudest.
4. **Make fingerprints.** One peak alone is not very specific, so I pair each
   peak with a few peaks right after it. Each pair becomes a number:
   `(frequency 1, frequency 2, time between them)` packed into 26 bits.
   A 3-minute song gives about 15,000 of these hashes.
5. **Match.** I look up the recording's hashes in SQLite. For every hit I
   compute `time in the song - time in the recording`. If the clip really
   comes from a song, all its true hits share the *same* difference (the
   moment where the recording started), while random hits are spread out.
   So I count hits per song and per difference, and the tallest pile wins.
   If no pile is tall enough, or two songs are almost tied, the answer is
   "I don't know this one".

The whole search is one SQL query:

```sql
SELECT f.song_id, f.offset - q.offset AS delta, COUNT(*) AS score
FROM query_hashes AS q
JOIN fingerprints AS f ON f.hash = q.hash
GROUP BY f.song_id, delta
ORDER BY score DESC
LIMIT 20;
```

## Why the index matters

The fingerprints table has millions of rows, and the query above has to find
the rows for ~600 hashes. Without an index SQLite reads the whole table for
each one. With a B-tree index on `hash` it jumps straight to them, like the
index at the back of a book.

Measured with `scripts/benchmark_index.py` on 910,000 fingerprints:

| | median search time |
|---|---|
| without index | 17,522 ms |
| with index | 11.8 ms |

That's about **1,500x faster**. (SQLite can build a temporary index by itself
when it sees a slow join, so the benchmark turns that off with
`PRAGMA automatic_index = OFF` to measure the honest "no index" case.)

## Choosing the slice size

Short slices tell you *when* something happens but blur *which* frequency it
is. Long slices do the opposite. 2,048 samples (186 ms, 5.4 Hz per bin) is
the middle ground:

![Frame size comparison](docs/img/frame_size_comparison.png)

## Try it

You need Python 3.11 or newer. On Windows (PowerShell):

```powershell
git clone https://github.com/davidpomaresp/Costella.git
cd Costella
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest
```

If PowerShell won't run `Activate.ps1`, run
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and try again.

Then:

```powershell
python scripts\download_songs.py --count 220 --holdout 20   # free-licensed songs into music\
python scripts\ingest.py                                     # fingerprint them into data\constela.db
python scripts\recognize.py music\001_some_song.mp3 --start 30 --seconds 8
python scripts\record.py                                     # from the microphone
uvicorn web.app:app --reload                                 # web page at http://127.0.0.1:8000
```

Other tools:

```powershell
python scripts\plot_spectrogram.py music\001_some_song.mp3 --seconds 10 --peaks
python scripts\benchmark_index.py
python scripts\evaluate.py
```

## What's in the repo

```
src/constela/
  audio.py          load any audio file as mono samples at 11,025 Hz
  spectrogram.py    framing + Hann window + FFT, written by hand
  peaks.py          the "constellation": local maxima of the spectrogram
  hashing.py        pairs of peaks -> 26-bit hashes
  db.py, sql/       SQLite schema and every query, hand-written
  recognizer.py     search + the "I don't know" decision
  noise.py          noise at a given SNR, phone-like filter
  config.py         every tunable parameter in one place
web/                FastAPI server + plain JavaScript page
scripts/            command-line tools (download, ingest, recognize, evaluate...)
tests/              pytest tests (synthetic songs, so no audio files needed)
catalog/songs.csv   every song I use, with its source and license
```

## Design decisions

- **11,025 Hz, mono.** Recognition lives below ~5 kHz; less data means faster
  fingerprinting and smaller databases.
- **Peaks instead of the whole spectrogram.** Far less data, and much more
  robust to noise and to different microphones.
- **Pairs instead of single peaks.** A pair is thousands of times more
  specific, and it doesn't depend on when the recording started.
- **Matching in SQL.** The join + group by does the heavy lifting inside
  SQLite, so Python only receives the top 20 candidates.
- **Two rules for "unknown".** A minimum score (random coincidences do
  happen in a big database) and a clear gap to the second-best song.
- **The browser sends WAV.** The page captures raw samples and builds the WAV
  file itself, so the server needs no decoder for browser formats.

## Limitations

- It recognizes a *recording* of a song, not a cover, a live version or someone
  humming it: those have different peaks.
- Changing the speed or pitch of a song breaks the fingerprints.
- SQLite on one machine is fine for thousands of songs; millions would need a
  different storage design (sharding, an in-memory hash table...).

## About the music

I only use free-licensed music (CC0, CC BY, CC BY-SA or public domain),
downloaded from the [Internet Archive](https://archive.org/details/netlabels)
netlabels collection. The audio files stay on my computer and are never
uploaded here. Every song, with its source and license, is listed in
[catalog/songs.csv](catalog/songs.csv).

## Tech

Python · NumPy · SciPy · Matplotlib · SQLite · FastAPI · plain JavaScript · pytest
