# Constela - Plan

Small tasks, one at a time. Claude writes the code (marks **[D]**/**[C]** are
kept from the original plan: **[D]** = key part, explained in detail),
**[T]** = theory/explanation first.
A phase is closed only when everything works **and david confirms it**.

## Phase 0 - Setup
- [x] [C] Repository structure, `.gitignore` (no audio), `requirements.txt`, pytest config
- [x] [C] `CLAUDE.md` with the working rules, this `PLAN.md`
- [x] [C] Song catalog `catalog/songs.csv` (source + license per song)
- [ ] [D] Create the venv on Windows and run `pytest` (all tests green)

## Phase 1 - Load a song and draw its spectrogram
- [x] [T] Digital sound: sampling, sample rate, bit depth, Nyquist
- [x] [C] `audio.load_audio`: read WAV, int -> float, stereo -> mono, resample to 11025 Hz
- [x] [D] `spectrogram.frame_signal`: cut the signal into overlapping frames
- [x] [T] FFT, windowing (why Hann), frequency resolution vs time resolution
- [x] [D] `spectrogram.compute_spectrogram`: window + FFT + magnitude
- [x] [C] `scripts/plot_spectrogram.py` working with `--demo` (chirp) and a real song
- [ ] [D] Pick 1-3 free-licensed songs, record them in `catalog/songs.csv`, convert to WAV
- [x] [D] Experiment: frame size 512 / 2048 / 8192 - what changes in the picture and why
- [ ] 3 interview questions + corrections
- [ ] david confirms phase 1 is done

## Phase 2 - Fingerprints and clean-clip recognition
- [ ] [T] What makes a good fingerprint: robust, discriminative, compact
- [ ] [D] Peak detection in the spectrogram (local maxima + threshold) - "constellation map"
- [ ] [C] Plot peaks on top of the spectrogram
- [ ] [T] Pair hashing: anchor peak + target zone -> (f1, f2, dt)
- [ ] [D] Build hashes from peak pairs
- [ ] [T] SQLite basics for this project, schema design, what an index is (B-tree)
- [ ] [D] Schema + hand-written SQL: `songs`, `fingerprints(hash, song_id, offset)`
- [ ] [C] Ingest script: catalog -> WAV -> hashes -> DB
- [ ] [T] Time-offset matching: why a histogram of `db_offset - query_offset` finds the song
- [ ] [D] Search: look up hashes, group by song and offset delta, pick best score
- [ ] [D] Benchmark search time **with and without** the index on `hash`
- [ ] [C] CLI: `recognize.py clip.wav`
- [ ] Test: random clean clips (5 s, 10 s) of indexed songs are recognized
- [ ] 3 interview questions + corrections, david confirms

## Phase 3 - Real world: microphone, noise, metrics, "unknown"
- [ ] [C] Record from the microphone to WAV
- [ ] [D] Add noise at a given SNR (white noise, background chatter)
- [ ] [D] Decide the "I don't know this song" rule (score threshold, ratio best/second)
- [ ] [C] Grow the catalog to 200+ free-licensed songs (script + licenses)
- [ ] [D] Evaluation script: hit rate, false positives, search time
- [ ] [C] Charts: accuracy vs SNR, vs seconds recorded, vs number of songs; time vs #songs
- [ ] Analyse results, tune parameters, write down decisions
- [ ] 3 interview questions + corrections, david confirms

## Phase 4 - Web and publication
- [ ] [C] FastAPI endpoint: upload audio clip -> result JSON
- [ ] [C] Plain JS page with a "record" button (MediaRecorder) and result display
- [ ] [C/D] Deploy a public demo (free hosting) with a small free-licensed catalog
- [ ] [C/D] README: how it works, charts, design decisions, limitations, licenses/credits
- [ ] 3 interview questions + corrections, david confirms
