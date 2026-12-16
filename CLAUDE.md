# CLAUDE.md - rules for working on Constela

Constela is a Shazam-like song recognizer built **from scratch** by david, a
2nd-year software engineering student, as a CV project. He must understand
every line and be able to defend it in a job interview. Teaching comes first;
speed comes second.

## Language
- Talk to david in **Spanish**.
- Code, comments, docstrings, commit messages, PLAN.md and README: **English**.

## How we work
1. **Explain before coding.** Every new concept is explained in simple Spanish,
   with a concrete example (numbers, a tiny drawing, a small array), before
   any code is touched.
2. **Claude writes all the code** (david's decision, 2026-12-16), including
   the key parts: spectrogram, peak detection, fingerprints, SQL queries and
   search. Code must stay simple and well commented, and every key function
   is **explained to david in Spanish** (what it does, why, a small example)
   so he can defend it in an interview.
3. Every function ships with pytest tests.
4. **After each step:** ask david 3 interview-style questions about it and
   correct his answers honestly (say clearly what is wrong or incomplete).
5. **Never move to the next phase** until the current one works (tests green,
   demo runs) **and david confirms it**.

## Technical rules
- david works on **Windows**: give PowerShell commands (`.venv\Scripts\Activate.ps1`,
  backslashes in paths) and avoid Unix-only tooling.
- Python for algorithm and server: NumPy, SciPy, Matplotlib, FastAPI, pytest. Java is allowed.
- **Forbidden:** any library that recognizes songs or generates audio
  fingerprints (e.g. dejavu, chromaprint/acoustid, audfprint, librosa-based
  fingerprinting). Also do not use `scipy.signal.spectrogram`/`stft` or
  `matplotlib.specgram` inside the key parts: they are built by hand.
- **SQLite with hand-written SQL, no ORM.** Explain indexes, and benchmark
  search time **with and without** the index.
- Web: plain JavaScript, no frameworks.
- Tests live in `tests/`, run with `pytest` from the repo root.

## Music and licensing
- Only music with a **free license** (CC0, CC BY, CC BY-SA, Public Domain).
- **Never commit audio files.** They live in `music/` (git-ignored).
- Every song must be recorded in `catalog/songs.csv` with its source URL and license.

## Phases (details and tasks in PLAN.md)
1. Load a song and draw its spectrogram.
2. Peaks -> pair hashes (fingerprints) -> SQLite -> recognize clean clips by time-offset matching.
3. Microphone + noise; metrics (hits, false positives, search time vs noise /
   seconds recorded / number of songs, target 200+ songs); answer "unknown".
4. Web page with a record button, published demo, README with charts,
   decisions and limitations.

Keep PLAN.md checkboxes up to date as tasks are finished.
