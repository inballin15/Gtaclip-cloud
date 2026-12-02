"""Grab full-quality (1080p60) pieces of a Twitch VOD for hand-made edits (Dec 1).
Usage: python grab_footage.py <vod id> "start-end,start-end,..."  (seconds on the VOD's timeline)
Each piece is written to grab/vod<id>_<start>_<end>.mp4 (time 0 = start)."""
import concurrent.futures as cf
import os
import re
import subprocess
import sys
import urllib.request

import imageio_ffmpeg
import yt_dlp

FF = os.environ.get("IMAGEIO_FFMPEG_EXE") or imageio_ffmpeg.get_ffmpeg_exe()
vod, ranges = sys.argv[1], sys.argv[2]
with yt_dlp.YoutubeDL({"quiet": True, "format": "1080p60/best"}) as y:
    info = y.extract_info(f"https://www.twitch.tv/videos/{vod}", download=False)
url = info["url"]
base = url.rsplit("/", 1)[0] + "/"
txt = urllib.request.urlopen(url).read().decode()
mp = re.search(r'#EXT-X-MAP:URI="([^"]+)"', txt)
init = urllib.request.urlopen(base + mp.group(1)).read() if mp else b""
segs, t, dur = [], 0.0, 0.0
for line in txt.splitlines():
    if line.startswith("#EXTINF:"):
        dur = float(line[8:].split(",")[0])
    elif line and not line.startswith("#"):
        segs.append((t, dur, line)); t += dur
os.makedirs("grab", exist_ok=True)
for r in ranges.split(","):
    a, b = [float(v) for v in r.split("-")]
    pick = [s for s in segs if s[0] + s[1] > a and s[0] < b]
    with cf.ThreadPoolExecutor(12) as ex:
        data = list(ex.map(lambda s: urllib.request.urlopen(base + s[2]).read(), pick))
    raw = f"grab/_raw.mp4"
    with open(raw, "wb") as f:
        f.write(init); [f.write(d) for d in data]
    out = f"grab/vod{vod}_{int(a)}_{int(b)}.mp4"
    off = a - pick[0][0]
    subprocess.run([FF, "-y", "-loglevel", "error", "-i", raw, "-ss", f"{off:.3f}", "-t", f"{b - a:.3f}",
                    "-c:v", "libx264", "-preset", "fast", "-crf", "12", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", out], check=True)
    os.remove(raw)
    print("saved", out, os.path.getsize(out) // 1_000_000, "MB", flush=True)
