# Constela

Hold up your phone, record a few seconds of a song, and get its name back.
That's what Shazam does, and Constela is my attempt to build the same idea
from scratch to understand how it really works.

No ready-made recognition libraries: just Python, NumPy, a bit of signal
processing and a SQLite database with hand-written SQL.

> **Status:** early days. I'm on phase 1, turning audio into a spectrogram.
> You can follow the roadmap in [PLAN.md](PLAN.md).

## How it works (the short version)

1. **Listen.** A song is just a long list of numbers (audio samples).
2. **See.** A *spectrogram* shows which frequencies are playing at each moment.
3. **Pick the stars.** The loudest points in that picture form a
   "constellation" (hence the name). These points survive noise well.
4. **Make fingerprints.** Pairs of points become short hashes, saved in SQLite.
5. **Match.** A recording's hashes are looked up in the database. The song
   whose matches line up in time is the answer. If nothing lines up, the
   answer is "I don't know this one".

## Roadmap

| Phase | Goal                                                         | Status      |
|-------|--------------------------------------------------------------|-------------|
| 1     | Load a song and draw its spectrogram                         | In progress |
| 2     | Fingerprints in SQLite, recognize clean clips                | Not started |
| 3     | Microphone, noise, accuracy and speed metrics (200+ songs)   | Not started |
| 4     | Web page with a record button and a public demo              | Not started |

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

Draw a spectrogram:

```powershell
python scripts\plot_spectrogram.py --demo                 # synthetic test sound
python scripts\plot_spectrogram.py music\001_song.wav     # a real song
```

Here's the demo sound: a tone that slides from 200 Hz up to 4 kHz, plus a
steady 1 kHz note. Time runs left to right, pitch goes up, brighter means louder.

![Demo spectrogram](docs/img/demo_spectrogram.png)

## What's in the repo

```
src/constela/       the code: audio loading, spectrogram, ...
tests/              pytest tests
scripts/            small command-line tools
catalog/songs.csv   every song I use, with its source and license
```

## About the music

I only use free-licensed music (CC0, CC BY, CC BY-SA or public domain).
The audio files stay on my computer and are never uploaded here. Every song,
with its source and license, is listed in [catalog/songs.csv](catalog/songs.csv).

## Tech

Python · NumPy · SciPy · Matplotlib · SQLite · pytest, plus FastAPI and
plain JavaScript for the web part later on.
