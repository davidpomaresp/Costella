"""Download free-licensed songs from the Internet Archive and add them to the catalog.

It searches the "netlabels" collection (independent labels that publish under
Creative Commons), keeps only CC BY, CC BY-SA, CC0 or public domain items,
downloads ONE mp3 per album (so we get many different artists) and writes the
title, artist, license and source page of each song to catalog/songs.csv.

Audio goes to music/ (git-ignored). The last ``--holdout`` songs are marked
``split=holdout``: they are NOT put in the database and are used to test
the "I don't know this song" answer.

Usage:
    python scripts/download_songs.py --count 220 --holdout 20
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import time
import urllib.parse
import urllib.request
from datetime import date

import _setup_path  # noqa: F401
from _setup_path import ROOT

CATALOG = ROOT / "catalog" / "songs.csv"
MUSIC = ROOT / "music"
FIELDS = ["id", "file_name", "title", "artist", "license", "source_url", "added_on", "split", "notes"]
USER_AGENT = "constela-student-project/0.1"

QUERY = (
    "collection:netlabels AND mediatype:audio AND ("
    "licenseurl:*creativecommons.org/licenses/by/* OR "
    "licenseurl:*creativecommons.org/licenses/by-sa/* OR "
    "licenseurl:*creativecommons.org/publicdomain/*)"
)


def get_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def license_name(url: str) -> str | None:
    """'http://creativecommons.org/licenses/by-sa/3.0/' -> 'CC BY-SA 3.0'."""
    m = re.search(r"creativecommons\.org/licenses/(by|by-sa)/([\d.]+)", url)
    if m:
        return f"CC {m.group(1).upper()} {m.group(2)}"
    if "publicdomain/zero" in url:
        return "CC0 1.0"
    if "publicdomain/mark" in url:
        return "Public Domain"
    return None  # NC / ND / unknown: not accepted


def search(page: int, rows: int = 100) -> list[dict]:
    params = [("q", QUERY), ("fl[]", "identifier"), ("fl[]", "title"), ("fl[]", "creator"),
              ("fl[]", "licenseurl"), ("sort[]", "downloads desc"), ("rows", rows), ("page", page),
              ("output", "json")]
    url = "https://archive.org/advancedsearch.php?" + urllib.parse.urlencode(params)
    return get_json(url)["response"]["docs"]


def pick_track(identifier: str) -> dict | None:
    """Choose one mp3 between 1 and 10 minutes long from an item."""
    files = get_json(f"https://archive.org/metadata/{identifier}").get("files", [])
    for f in files:
        name = f.get("name", "")
        if not name.lower().endswith(".mp3") or "sample" in name.lower():
            continue
        try:
            length = float(f.get("length", 0))
        except ValueError:  # sometimes "mm:ss"
            parts = str(f.get("length", "0")).split(":")
            length = sum(float(p) * 60**i for i, p in enumerate(reversed(parts)))
        if 60 <= length <= 600:
            return f
    return None


def as_text(v) -> str:
    return (v[0] if isinstance(v, list) else v or "").strip()


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")[:40] or "x"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--count", type=int, default=220, help="total songs wanted in the catalog")
    parser.add_argument("--holdout", type=int, default=20, help="how many of them stay OUT of the database")
    args = parser.parse_args()

    MUSIC.mkdir(exist_ok=True)
    with open(CATALOG, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    seen_sources = {r["source_url"] for r in rows}
    seen_artists = {r["artist"].lower() for r in rows}
    print(f"catalog has {len(rows)} songs, target {args.count}")

    page = 1
    while len(rows) < args.count:
        docs = search(page)
        if not docs:
            print("no more search results")
            break
        for doc in docs:
            if len(rows) >= args.count:
                break
            ident = doc["identifier"]
            source = f"https://archive.org/details/{ident}"
            lic = license_name(as_text(doc.get("licenseurl")))
            artist = as_text(doc.get("creator")) or "Unknown"
            if not lic or source in seen_sources or artist.lower() in seen_artists:
                continue
            try:
                track = pick_track(ident)
                if track is None:
                    continue
                song_id = f"{len(rows) + 1:03d}"
                file_name = f"{song_id}_{slug(artist)}_{slug(track.get('title') or track['name'])}.mp3"
                url = f"https://archive.org/download/{ident}/{urllib.parse.quote(track['name'])}"
                req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
                with urllib.request.urlopen(req, timeout=120) as r, open(MUSIC / file_name, "wb") as out:
                    out.write(r.read())
            except Exception as e:  # network hiccup, broken item...: skip it
                print(f"  skipped {ident}: {e}")
                continue
            rows.append({
                "id": song_id, "file_name": file_name,
                "title": as_text(track.get("title")) or track["name"].rsplit(".", 1)[0],
                "artist": artist, "license": lic, "source_url": source,
                "added_on": date.today().isoformat(), "split": "db",
                "notes": f"album: {as_text(doc.get('title'))}; license url: {as_text(doc.get('licenseurl'))}",
            })
            seen_sources.add(source)
            seen_artists.add(artist.lower())
            print(f"  {song_id} {artist} - {rows[-1]['title']} [{lic}]")
            time.sleep(0.5)  # be polite to archive.org
            if len(rows) % 10 == 0:
                write_catalog(rows, args.holdout)
        page += 1

    write_catalog(rows, args.holdout)
    print(f"catalog now has {len(rows)} songs")


def write_catalog(rows: list[dict], holdout: int) -> None:
    for i, r in enumerate(rows):
        r.setdefault("split", "db")
        r["split"] = "holdout" if i >= len(rows) - holdout else "db"
    with open(CATALOG, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
