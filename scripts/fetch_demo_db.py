"""Download the demo database (fingerprints only, no audio) from the GitHub release.

Used by the deployed demo during its build. Locally you can simply run
scripts/ingest.py instead.
"""

from __future__ import annotations

import gzip
import shutil
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
URL = "https://github.com/davidpomaresp/Costella/releases/download/demo-db/constela.db.gz"
OUT = ROOT / "data" / "constela.db"


def main() -> None:
    OUT.parent.mkdir(exist_ok=True)
    print(f"Downloading {URL}")
    with urllib.request.urlopen(URL, timeout=300) as r, gzip.open(r) as gz, open(OUT, "wb") as f:
        shutil.copyfileobj(gz, f)
    print(f"Saved {OUT} ({OUT.stat().st_size / 1e6:.0f} MB)")


if __name__ == "__main__":
    main()
