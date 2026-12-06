"""RECIPE (Dec 5 2026) - "everyone reacting to Drake" (Fortnite Out of Time: Drake revealed as Captain X).
Drake's reveal speech cut across different streamers' screens, then their reactions. ORIGINAL stream audio kept
(event music + voices - Nicholas: "keep the music in the videos"). 1080x1920: game on top, streamer's face big below.
Inputs: /tmp/dr/c/<login>_clip_NN.mp4 (raw-footage release, Actions "best clips" window 2026-12-05:2026-12-06,
match "drake|captain|out of time|fortnite event|live event").
Run: python3 edits/drake_edit.py -> /tmp/dr/Drake_Fortnite_reactions.mp4 (under 100 MB)
"""
import subprocess
from pathlib import Path

T = Path("/tmp/dr"); C = T / "c"; W = T / "w"; W.mkdir(exist_ok=True)
FPS = 30
CAM = {"lacy_clip_00": (0.0651, 0.0042, 0.1714, 0.2708), "kaicenat_clip_01": (0.0581, 0.3819, 0.0940, 0.1486),
       "clix_clip_00": (0.0996, 0.2877, 0.1422, 0.150), "nickeh30_clip_00": (0.0, 0.1445, 0.3325, 0.5254)}
# (clip, start, end, layout)  split = game top + face below / full = the clip itself fills the screen (IRL phone)
SHOTS = [
    ("lacy_clip_00", 7.75, 11.7, "split"),       # "That's Drake! That's Drake! That's Drake! That's Drake!"
    ("kaicenat_clip_01", 21.3, 23.4, "split"),  # Drake: "the stars have aligned"
    ("lacy_clip_00", 35.9, 36.6, "split"),      # "our treasure"
    ("kaicenat_clip_01", 26.1, 26.8, "split"),  # "our map"
    ("lacy_clip_00", 38.3, 39.0, "split"),      # "our plan"
    ("kaicenat_clip_01", 32.4, 36.0, "split"),  # "and we did this together, so let's get it"
    ("clix_clip_00", 11.0, 15.0, "split"),      # DRAKE APPEARS
    ("lacy_clip_01", 13.2, 16.7, "full"),       # "That's a Fortnite skin! That's a Fortnite skin! Oh my god"
    ("nickeh30_clip_00", 0.0, 4.8, "split"),    # "oh my gosh, we know it's you bro"
]


def run(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)


def src(name):
    return str(next(C.glob(name + "*.mp4")))


def shot(i, name, a, b, lay):
    d = b - a; n = int(round(d * FPS)); out = W / f"s{i:02d}.mp4"
    z = "(1+0.18*pow(max(0,1-n/4),2))"     # zoom-blur whip into every shot
    zoom = f"scale=w='trunc(1080*{z}/2)*2':h='trunc(1920*{z}/2)*2':eval=frame,crop=1080:1920"
    blur = "gblur=sigma=12:enable='lt(n,2)',gblur=sigma=4:enable='between(n,2,3)'"
    if lay == "full":
        f = (f"[0:v]fps={FPS},split[f1][f2];[f1]scale=-2:1920,crop=1080:1920,boxblur=30:2,eq=brightness=-0.3[bg];"
             f"[f2]scale=-2:1500:flags=lanczos,crop='min(iw,1080)':1500[fg];[bg][fg]overlay=(W-w)/2:210,{zoom},{blur},setsar=1,format=yuv420p[v]")
    else:
        x, y, w, h = CAM[name]
        px, py = w * 0.06, h * 0.06
        x, y = max(0.0, x - px), max(0.0, y - py); w, h = min(1 - x, w + 2 * px), min(1 - y, h + 2 * py)
        f = (f"[0:v]fps={FPS},split=3[s1][s2][s3];[s1]scale=-2:1920,crop=1080:1920,boxblur=30:2,eq=brightness=-0.3[bg];"
             f"[s2]scale=1080:608:flags=lanczos,unsharp=5:5:0.5[top];"
             f"[s3]crop=iw*{w:.4f}:ih*{h:.4f}:iw*{x:.4f}:ih*{y:.4f},hqdn3d=1:1:2:2,"
             f"scale='min(iw*3,900)':-2:flags=lanczos,unsharp=5:5:0.7:3:3:0.3,crop='min(iw,1000)':'min(ih,900)'[face];"   # Dec 6: max 2x - sharp
             f"[bg][top]overlay=0:230[t1];[t1][face]overlay=(W-w)/2:880+(900-h)/2,{zoom},{blur},setsar=1,format=yuv420p[v]")
    run("-ss", f"{a}", "-t", f"{d}", "-i", src(name), "-filter_complex", f, "-map", "[v]", "-map", "0:a",
        "-frames:v", str(n), "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-af", ("dynaudnorm=f=150:g=7:p=0.9," if lay == "full" else "") + f"aresample=48000,loudnorm=I=-14:TP=-1.5:LRA=9,afade=t=in:d=0.02,afade=t=out:st={d - 0.04:.3f}:d=0.04",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-t", f"{d}", str(out))
    return out


def main():
    parts = [shot(i, *s) for i, s in enumerate(SHOTS)]
    lst = W / "list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in parts))
    out = T / "Drake_Fortnite_reactions.mp4"
    run("-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "libx264", "-preset", "slow", "-b:v", "14M", "-maxrate", "18M",
        "-bufsize", "28M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(out))
    print("done", out)


if __name__ == "__main__":
    main()
