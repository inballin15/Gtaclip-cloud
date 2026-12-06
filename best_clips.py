import os
"""Best-of footage for hand-made edits (Dec 3): a streamer's most-watched GTA 6 Twitch clips of ALL time (not just
recent ones), downloaded at full quality, with word timings for captions.
Usage: python best_clips.py <login> <how many to download> [extra audio file to transcribe]
Writes grab/clip_<n>_<id>.mp4 and prints one 'CLIP' line per clip (views, title, length) and 'WORDS' lines."""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import imageio_ffmpeg
import numpy as np

import fetch_clips as fc

login, n = sys.argv[1], int(sys.argv[2])
IDS = [x for x in (sys.argv[4] if len(sys.argv) > 4 else "").split(",") if x]   # exact clip ids to fetch instead
extra = sys.argv[3] if len(sys.argv) > 3 else ""
h = fc.twitch_headers()
uid = fc.helix(h, "users", login=login)["data"][0]["id"]
game = str(fc.CFG["game_id"])
clips, cur = [], None
start = (datetime.now(timezone.utc) - timedelta(days=365)).strftime("%Y-%m-%dT%H:%M:%SZ")
end = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
WIN = sys.argv[5] if len(sys.argv) > 5 else ""   # Dec 4: optional "YYYY-MM-DD:YYYY-MM-DD" (e.g. launch week)
if WIN:
    a_, b_ = WIN.split(":")
    start, end = f"{a_}T00:00:00Z", f"{b_}T23:59:59Z"
for _ in range(10):   # Twitch gives the most-viewed first; read a few pages to be sure
    p = {"broadcaster_id": uid, "first": 100, "started_at": start, "ended_at": end}
    if cur:
        p["after"] = cur
    r = fc.helix(h, "clips", **p)
    clips += r.get("data") or []
    cur = (r.get("pagination") or {}).get("cursor")
    if not cur:
        break
MATCH = os.environ.get("MATCH", "").strip()   # Dec 5: e.g. "captain x|drake|fortnite" -> any game, titles matching
if MATCH:
    import re as _re
    gta = [c for c in clips if _re.search(MATCH, c.get("title", ""), _re.I)]
else:
    gta = [c for c in clips if str(c.get("game_id")) == game]
if IDS:   # specific clips (e.g. a store robbery for an edit), in the order given
    gta = [c for i in IDS for c in (fc.helix(h, "clips", id=i).get("data") or [])]
gta.sort(key=lambda c: -c.get("view_count", 0))
for i, c in enumerate(gta[:40]):
    print("CLIP", i, c["view_count"], round(c.get("duration", 0), 1), c["created_at"][:10], c["id"], json.dumps(c["title"]), "VOD", c.get("video_id") or "-", c.get("vod_offset"), flush=True)
out = Path("grab"); out.mkdir(exist_ok=True)
from faster_whisper import WhisperModel
m = WhisperModel("small", device="cpu", compute_type="int8")


def words(path: Path) -> list:
    pcm = subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000",
                          "-f", "f32le", "-"], capture_output=True, check=True).stdout
    segs, _ = m.transcribe(np.frombuffer(pcm, np.float32), language="en", word_timestamps=True)
    return [[round(w.start, 2), round(w.end, 2), w.word.strip()] for s in segs for w in (s.words or [])]


for i, c in enumerate(gta[:n] if not IDS else gta):
    try:
        f = fc.download(c["url"], out)
        dst = out / (f"pick_{c['id'][:40]}.mp4" if IDS else (f"{login}_" if WIN else "") + f"clip_{i:02d}_{c['id'][:40]}.mp4")
        f.rename(dst)
        print("WORDS", dst.name, json.dumps(words(dst)), flush=True)
    except Exception as e:  # noqa: BLE001
        print("skip", c["id"], e, flush=True)
if extra and Path(extra).exists():
    print("WORDS", Path(extra).name, json.dumps(words(Path(extra))), flush=True)
