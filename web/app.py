"""Web server: a tiny API + the static page with the record button.

Run (from the repository root):
    uvicorn web.app:app --reload
then open http://127.0.0.1:8000

Endpoints:
    POST /api/recognize   audio file (WAV from the browser, or any WAV/MP3/OGG/FLAC) -> JSON
    GET  /api/stats       how many songs and fingerprints are in the database
    GET  /api/songs       the songs (title, artist, license, source) - for credits
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from constela import db  # noqa: E402
from constela.audio import load_audio_bytes  # noqa: E402
from constela.recognizer import recognize  # noqa: E402

DB_PATH = os.environ.get("CONSTELA_DB", str(ROOT / "data" / "constela.db"))
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB is ~50 s of 48 kHz WAV
MAX_SECONDS = 20                     # we only look at the first 20 s

app = FastAPI(title="Constela", version="0.1.0")
STATIC = Path(__file__).parent / "static"


def get_conn():
    # One connection per request: simple and safe with SQLite.
    return db.connect(DB_PATH)


@app.post("/api/recognize")
async def api_recognize(file: UploadFile = File(...)):
    data = await file.read()
    if not data:
        raise HTTPException(400, "empty file")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "file too large (max 10 MB)")
    try:
        samples, sr = load_audio_bytes(data)
    except Exception:
        raise HTTPException(415, "could not read the audio (send WAV, MP3, OGG or FLAC)")
    samples = samples[: MAX_SECONDS * sr]

    t0 = time.perf_counter()
    conn = get_conn()
    try:
        result = recognize(conn, samples, sr)
    finally:
        conn.close()
    total_ms = (time.perf_counter() - t0) * 1000

    body = {
        "known": result.known,
        "score": result.score,
        "second_score": result.second_score,
        "query_hashes": result.n_query_hashes,
        "search_ms": round(result.search_ms, 1),
        "total_ms": round(total_ms, 1),
        "seconds_received": round(len(samples) / sr, 1),
    }
    if result.known:
        s = result.song
        body["song"] = {"title": s.title, "artist": s.artist, "license": s.license, "source_url": s.source_url}
        body["offset_s"] = round(result.offset_s, 1)
    return body


@app.get("/api/stats")
def api_stats():
    conn = get_conn()
    try:
        return {"songs": db.count_songs(conn), "fingerprints": db.count_fingerprints(conn)}
    finally:
        conn.close()


@app.get("/api/songs")
def api_songs():
    conn = get_conn()
    try:
        return [{"title": s.title, "artist": s.artist, "license": s.license, "source_url": s.source_url}
                for s in db.list_songs(conn)]
    finally:
        conn.close()


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
