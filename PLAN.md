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
- [x] [T] What makes a good fingerprint: robust, discriminative, compact
- [x] [D] Peak detection in the spectrogram (local maxima + threshold) - "constellation map"
- [x] [C] Plot peaks on top of the spectrogram
- [x] [T] Pair hashing: anchor peak + target zone -> (f1, f2, dt)
- [x] [D] Build hashes from peak pairs
- [x] [T] SQLite basics for this project, schema design, what an index is (B-tree)
- [x] [D] Schema + hand-written SQL: `songs`, `fingerprints(hash, song_id, offset)`
- [x] [C] Ingest script: catalog -> WAV -> hashes -> DB
- [x] [T] Time-offset matching: why a histogram of `db_offset - query_offset` finds the song
- [x] [D] Search: look up hashes, group by song and offset delta, pick best score
- [x] [D] Benchmark search time **with and without** the index on `hash`
- [x] [C] CLI: `recognize.py clip.wav`
- [x] Test: clean and noisy clips (synthetic songs) recognized, with position; unknown clips rejected. Real songs: pending
- [ ] 3 interview questions + corrections, david confirms

## Phase 3 - Real world: microphone, noise, metrics, "unknown"
- [x] [C] Record from the microphone (`scripts/record.py`)
- [x] [D] Add noise at a given SNR (white noise, background music, phone filter)
- [x] [D] "I don't know this song" rule (score threshold + ratio best/second)
- [x] [C] Download script for 200+ free-licensed songs with licenses (`scripts/download_songs.py`)
- [ ] Download the songs and build the real database
- [x] [D] Evaluation script: hit rate, false positives, search time (tested on synthetic songs)
- [x] [C] Charts: accuracy vs SNR, vs seconds recorded, vs number of songs; time vs #songs
- [ ] Run the evaluation on the real songs
- [ ] Analyse results, tune parameters, write down decisions
- [ ] 3 interview questions + corrections, david confirms

## Phase 4 - Web and publication
- [x] [C] FastAPI endpoint: upload audio clip -> result JSON
- [x] [C] Plain JS page with a "record" button (AudioWorklet -> WAV) and result display
- [x] [C] Deployment config (`render.yaml`, demo DB downloaded from a GitHub release)
- [ ] Publish the demo (needs a Render account)
- [ ] [C/D] README: how it works, charts, design decisions, limitations, licenses/credits
- [ ] 3 interview questions + corrections, david confirms
