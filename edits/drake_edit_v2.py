"""RECIPE v2 (Dec 5 2026) - Drake x Fortnite: the reveal (reactions + Drake's lines across streams, original audio),
a flash into DRAKE'S MUSIC FROM THE EVENT (Kai Cenat's stream, VOD 2950148853 at 3640+222 s: the colour-box
stage) with full-screen concert shots and streamers' reaction faces cut on the beat, then "Hey Fortnite, what's up".
Inputs: /tmp/dr/c/*.mp4 (best clips) + /tmp/dr/kai_event.mp4 (raw-footage: vod2950148853_3640_3980.mp4).
Run: python3 edits/drake_edit_v2.py -> /tmp/dr/Drake_Fortnite_reactions_v2.mp4
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import drake_edit as D   # noqa: E402  (part A shots + webcam boxes)

T = D.T; W = T / "w2"; W.mkdir(exist_ok=True); FPS = D.FPS
EV = T / "kai_event.mp4"
BED0, BEDN = 222.0, 24          # the song drop in Kai's grab; 24 beats (~16 s)
OUT0, OUT1 = 329.6, 333.2       # Drake: "Hey Fortnite, what's up"
CONCERT_AT = [223.6, 230.0, 241.6, 259.2, 262.0]   # concert picture windows with no emote wheel on screen (checked)
PART_A = D.SHOTS[:6]            # "That's Drake!" ... "so let's get it"
# reaction faces flashed during the song (picture only): (clip, start)
FACES = [("lacy_clip_00", 8.0), ("kaicenat_clip_01", 33.6), ("clix_clip_00", 12.0), ("nickeh30_clip_00", 1.6),
         ("lacy_clip_00", 9.9)]


def run(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)


def beat_len():
    """The song's beat (s) right after the drop."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(BED0), "-t", "20", "-i", str(EV), "-ac", "1", "-ar", "22050",
                        "-f", "s16le", "-"], capture_output=True, check=True)
    a = np.frombuffer(r.stdout, np.int16).astype(float) / 32768; sr, h, n = 22050, 256, 2048
    fr = np.lib.stride_tricks.sliding_window_view(a, n)[::h] * np.hanning(n)
    S = np.log1p(np.abs(np.fft.rfft(fr, axis=1)) * 10); f = np.maximum(0, np.diff(S, axis=0)).sum(1)
    f = np.maximum(f - np.convolve(f, np.ones(40) / 40, "same"), 0)
    ac = np.correlate(f, f, "full")[len(f) - 1:]; lo, hi = int(0.35 * sr / h), int(0.9 * sr / h)
    L = lo + int(np.argmax(ac[lo:hi])); per = L * h / sr
    off = max(range(L), key=lambda o: f[o::L].sum()) * h / sr
    return per, off


# Dec 6: the stage shown WIDE and sharp across the middle (1350x760 from 1080p, barely scaled), blurred copy fills the screen
WIDE = ("[0:v]fps={fps},split[w1][w2];[w1]scale=-2:1920,crop=1080:1920,boxblur=34:2,eq=brightness=-0.28:saturation=1.1[bg];"
        "[w2]scale=1350:-2:flags=lanczos,crop=1080:760,unsharp=3:3:0.4,"
        "scale=w='trunc(1080*{z}/2)*2':h='trunc(760*{z}/2)*2':eval=frame,crop=1080:760,eq=saturation=1.1[fg];"
        "[bg][fg]overlay=0:580,setsar=1,format=yuv420p[v]")


def concert(i, ss, d):   # full-screen concert from the middle (Kai's webcam sits top-left, outside the crop)
    out = W / f"c{i:02d}.mp4"; n = int(round(d * FPS))
    z = f"(1+0.03*n/{max(n, 1)})"
    run("-ss", f"{ss}", "-t", f"{d}", "-i", str(EV), "-filter_complex", WIDE.format(fps=FPS, z=z),
        "-map", "[v]", "-frames:v", str(n), "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "16", str(out))
    return out


def face(i, name, ss, d):   # a reaction face, big, punch-in + shake (no sound)
    out = W / f"f{i:02d}.mp4"; n = int(round(d * FPS))
    if name == "lacy_clip_01":
        crop = "scale=-2:1920,crop=1080:1920"
    else:
        x, y, w, h = D.CAM[name]
        # Dec 6: the webcam at up to 2.2x its real size (sharp), centred on a blurred copy of itself
        crop = (f"crop=iw*{w:.4f}:ih*{h:.4f}:iw*{x:.4f}:ih*{y:.4f},hqdn3d=1:1:2:2,split[c1][c2];"
                f"[c1]scale=-2:1920,crop=1080:1920,boxblur=34:2,eq=brightness=-0.3[cb];"
                f"[c2]scale='min(iw*3.4,900)':-2:flags=lanczos,unsharp=5:5:0.7:3:3:0.3[cf];[cb][cf]overlay=(W-w)/2:(H-h)/2")
    z = "(1+0.16*pow(max(0,1-n/5),2))"
    run("-ss", f"{ss}", "-t", f"{d}", "-i", D.src(name), "-filter_complex",
        f"[0:v]fps={FPS},{crop},scale=w='trunc(1080*{z}/2)*2+16':h='trunc(1920*{z}/2)*2+16':eval=frame,"
        f"crop=1080:1920:x='(iw-1080)/2+8*sin(n*2.3)*max(0,1-n/8)':y='(ih-1920)/2+6*cos(n*1.9)*max(0,1-n/8)',"
        f"eq=contrast=1.08:saturation=1.1,setsar=1,format=yuv420p[v]",
        "-map", "[v]", "-frames:v", str(n), "-r", str(FPS), "-c:v", "libx264", "-preset", "medium", "-crf", "16", str(out))
    return out


def main():
    # part A: the reveal, each shot with its own sound
    D.W = W
    a_parts = [D.shot(i, *s) for i, s in enumerate(PART_A)]
    lst = W / "a.txt"; lst.write_text("".join(f"file '{p}'\n" for p in a_parts))
    run("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(W / "A.mp4"))
    # part B: Drake's song, cut on its beat - concert 4 beats / face 2 beats ... concert 4 at the end
    per, off = beat_len(); s0 = BED0 + off
    plan, k, fi = [], 0, 0
    while k < BEDN:
        if k + 4 <= BEDN and (not plan or plan[-1][0] == "F" or fi >= len(FACES)):
            plan.append(("C", k, 4)); k += 4
        else:
            plan.append(("F", k, 2)); k += 2; fi += 1
    ends, vids, fi, ci = [], [], 0, 0
    for j, (kind, k0, nb) in enumerate(plan):
        t0 = round(k0 * per * FPS) / FPS; t1 = round((k0 + nb) * per * FPS) / FPS
        if kind == "C":
            vids.append(concert(j, CONCERT_AT[ci % len(CONCERT_AT)], t1 - t0)); ci += 1
        else:
            name, ss = FACES[fi % len(FACES)]; fi += 1
            vids.append(face(j, name, ss, t1 - t0))
    lb = round(BEDN * per * FPS) / FPS
    lst = W / "b.txt"; lst.write_text("".join(f"file '{p}'\n" for p in vids))
    run("-f", "concat", "-safe", "0", "-i", str(lst), "-ss", f"{s0}", "-t", f"{lb}", "-i", str(EV), "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-af", f"aresample=48000,loudnorm=I=-13:TP=-1.2:LRA=8,afade=t=in:d=0.03,afade=t=out:st={lb - 0.05:.3f}:d=0.05",
        "-c:a", "aac", "-b:a", "256k", "-t", f"{lb}", str(W / "B.mp4"))
    # part C: "Hey Fortnite, what's up"
    d = OUT1 - OUT0; n = int(round(d * FPS))
    run("-ss", f"{OUT0}", "-t", f"{d}", "-i", str(EV), "-filter_complex",
        WIDE.format(fps=FPS, z="1"),
        "-map", "[v]", "-map", "0:a", "-frames:v", str(n), "-r", str(FPS), "-c:v", "libx264", "-crf", "16",
        "-af", f"aresample=48000,loudnorm=I=-14:TP=-1.5,afade=t=out:st={d - 0.5:.2f}:d=0.5", "-c:a", "aac", "-b:a", "256k",
        str(W / "C.mp4"))
    # join A + B + C with a white flash into the song and into the outro
    la = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(W / "A.mp4")],
                              capture_output=True, text=True).stdout)
    fl = ",".join(f"eq=brightness='if(between(t,{x:.3f},{x + 0.14:.3f}),0.75*(1-(t-{x:.3f})/0.14),0)':eval=frame" for x in (la, la + lb))
    out = T / "Drake_Fortnite_reactions_v2.mp4"
    run("-i", str(W / "A.mp4"), "-i", str(W / "B.mp4"), "-i", str(W / "C.mp4"), "-filter_complex",
        "[0:a]aresample=48000,aformat=channel_layouts=stereo[a0];[1:a]aresample=48000,aformat=channel_layouts=stereo[a1];"
        "[2:a]aresample=48000,aformat=channel_layouts=stereo[a2];"
        f"[0:v][a0][1:v][a1][2:v][a2]concat=n=3:v=1:a=1[v][a];[v]{fl},format=yuv420p[vo]",
        "-map", "[vo]", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-b:v", "14M", "-maxrate", "18M", "-bufsize", "28M",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(out))
    print("done", out, "beat", round(per, 3), "parts", round(la, 2), round(lb, 2), round(d, 2))


if __name__ == "__main__":
    main()
