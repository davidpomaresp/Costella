# Constela

A Shazam-like song recognizer built from scratch in Python: spectrograms,
spectral peaks ("constellations"), hashed peak pairs as fingerprints, SQLite
for storage and time-offset matching for search.

> Work in progress - currently in **phase 1** (loading audio and drawing spectrograms).
> See [PLAN.md](PLAN.md).

## Setup (Windows, PowerShell)

```powershell
git clone https://github.com/davidpomaresp/Costella.git
cd Costella
py -m venv .venv          # needs Python 3.11 or newer
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
pytest
```

If PowerShell refuses to run `Activate.ps1`, run once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

## Usage

```powershell
python scripts\plot_spectrogram.py --demo
python scripts\plot_spectrogram.py music\001_song.wav --seconds 20
```

## Project layout

```
src/constela/      library code (audio loading, spectrogram, ...)
tests/             pytest tests
scripts/           command-line tools
catalog/songs.csv  every song used, with its source and license
music/             local audio files (git-ignored, never committed)
```

## Music

Only free-licensed music is used, and no audio is stored in this repository.
Sources and licenses are listed in [catalog/songs.csv](catalog/songs.csv).
