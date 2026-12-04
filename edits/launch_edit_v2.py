"""RECIPE v2 (Dec 4 2026) - "streamers playing GTA 6 for the first time": Trailer 1 + its song (Love Is a Long Road),
streamers' first reactions, VI logo ending. v2 = cold open on a scream, pinned hook text, bigger picture (1080x810),
big captions, zoom-blur whip into every shot, shake on reactions, flashes on the drops.
Inputs: /tmp/tr/trailer.mp4 (hand-edits branch: inputs/gta6_trailer1.mp4) + /tmp/tr/c/<login>_clip_NN.mp4
(raw-footage release; Actions "best clips" window 2026-11-18:2026-11-20).
SAFETY: the gameplay behind Kai / ohnePixel / Clix / IShowSpeed had nudity -> FACE-ONLY shots. Never show it.
Run: python3 edits/launch_edit_v2.py -> /tmp/tr/GTA6_launch_day_edit_v2.mp4 (under 100 MB)
"""
import subprocess
from pathlib import Path

T = Path("/tmp/tr"); C = T / "c"; W = T / "w2"; W.mkdir(exist_ok=True)
FONT = str(Path(__file__).resolve().parent.parent / "fonts" / "Inter-Bold.otf")
FPS, BW, BH = 30, 1080, 810
BY = 560                                   # band top (bottom at 1370; captions under it, hook above it)
TR = T / "trailer.mp4"
HOOK = ["streamers playing gta 6", "for the first time"]

CAM = {"kaicenat_clip_00": (0.0023, 0.4056, 0.1977, 0.3123), "clix_clip_00": (0.0508, 0.0880, 0.1531, 0.2420),
       "ishowspeed_clip_01": (0.0280, 0.4141, 0.1487, 0.2351), "ishowspeed_clip_00": (0.0, 0.43, 0.20, 0.235)}

# (kind, source, start, dur, caption)  T trailer / S streamer frame (safe screens only) / F face only
COLD = [("F", "ishowspeed_clip_01", 0.0, 0.9, "AAAH!")]
A = [("T", None, 3.0, 3.9, ""), ("S", "lacy_clip_00", 3.3, 2.7, "LUCIA... OH MY GOD"), ("T", None, 11.0, 1.8, ""),
     ("S", "jynxzi_clip_03", 4.9, 2.7, "GTA 6, COME ON!"), ("T", None, 13.2, 1.8, ""),
     ("F", "kaicenat_clip_00", 1.6, 1.7, "WHAT THE?!"), ("F", "ishowspeed_clip_00", 3.7, 1.4, "NOBODY GET TO SEE MY WIFE"),
     ("T", None, 17.9, 1.5, "")]
B = [("T", None, 69.9, 2.3, ""), ("F", "clix_clip_00", 3.0, 2.1, "WHAT DID I JUST GET MYSELF INTO"), ("T", None, 61.0, 2.2, ""),
     ("F", "ishowspeed_clip_01", 9.7, 1.3, "AAAH!"), ("T", None, 66.0, 1.4, ""), ("T", None, 77.0, 1.5, ""), ("T", None, 79.0, 5.6, "")]   # ends at 84.6 - "COMING 2025" appears at ~85.0 (out of date)
NAMES = {"lacy": "LACY", "jynxzi": "JYNXZI", "kaicenat": "KAI CENAT", "clix": "CLIX", "ishowspeed": "ISHOWSPEED"}


def run(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)


def src(name):
    return str(next(C.glob(name + "*.mp4")))


def esc(s):
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace(",", "\\,")


def shot(i, kind, name, ss, d, cap, hook=True, shake=False):
    out = W / f"v{i:02d}.mp4"
    n = int(round(d * FPS))
    # zoom-blur whip in (first 4 frames 1.22 -> 1.0) then a slow push (trailer) or settle (streamers)
    push = "0.05*n/%d" % n if kind == "T" else "0"
    z = f"(1+0.22*pow(max(0,1-n/4),2)+{push})"
    zoom = f"scale=w='trunc({BW}*{z}/2)*2+16':h='trunc({BH}*{z}/2)*2+16':eval=frame"
    sx = "8*sin(n*2.3)*max(0,1-n/10)" if shake else "0"
    sy = "6*cos(n*1.9)*max(0,1-n/10)" if shake else "0"
    cropz = f"crop={BW}:{BH}:x='(iw-{BW})/2+{sx}':y='(ih-{BH})/2+{sy}'"
    blur = "gblur=sigma=14:enable='lt(n,2)',gblur=sigma=5:enable='between(n,2,3)'"
    if kind == "T":
        inp = ["-ss", f"{ss}", "-t", f"{d}", "-i", str(TR)]
        f = f"[0:v]fps={FPS},scale=1440:810:flags=lanczos,crop={BW}:{BH},unsharp=5:5:0.7,{zoom},{cropz},{blur},setsar=1[b]"
    elif kind == "S":   # the streamer's screen, left part (their webcam sits left), scaled to the band
        inp = ["-ss", f"{ss}", "-t", f"{d}", "-i", src(name)]
        f = f"[0:v]fps={FPS},scale=1440:810:flags=lanczos,crop={BW}:{BH}:0:0,{zoom},{cropz},{blur},setsar=1[b]"
    else:               # face only, as big as fits, on a blurred copy of itself
        x, y, w, h = CAM[name]
        inp = ["-ss", f"{ss}", "-t", f"{d}", "-i", src(name)]
        f = (f"[0:v]fps={FPS},crop=iw*{w}:ih*{h}:iw*{x}:ih*{y},split[c1][c2];[c1]scale={BW}:{BH},boxblur=26:2,"
             f"eq=brightness=-0.15[bg];[c2]scale=-2:{BH}:flags=lanczos,unsharp=5:5:0.5[fg];[bg][fg]overlay=(W-w)/2:0,"
             f"{zoom},{cropz},{blur},setsar=1[b]")
    f += (f";[b]eq=contrast=1.07:saturation=1.1,vignette=PI/5,noise=alls=5:allf=t[b2];"
          f"color=black:s=1080x1920:r={FPS}:d={d}[bk];[bk][b2]overlay=0:{BY}:shortest=1")
    if hook:   # pinned hook (two lines, lowercase, white with a dark outline)
        for k, line in enumerate(HOOK):
            f += (f",drawtext=fontfile={FONT}:text='{esc(line)}':fontsize=64:fontcolor=white:borderw=5:bordercolor=black@0.85"
                  f":x=(w-text_w)/2:y={BY - 200 + k * 80}")
    if cap:    # big caption under the picture; pops in
        size = 74 if len(cap) <= 16 else 58
        f += (f",drawtext=fontfile={FONT}:text='{esc(cap)}':fontsize={size}:fontcolor=white:borderw=6:bordercolor=black"
              f":x=(w-text_w)/2:y={BY + BH + 50}:alpha='min(1,t/0.08)'")
    if name:
        who = NAMES[name.split("_")[0]]
        f += (f",drawbox=x=40:y={BY + 26}:w={30 + 21 * len(who)}:h=46:color=black@0.55:t=fill"
              f",drawtext=fontfile={FONT}:text='{who}':fontsize=30:fontcolor=white:x=55:y={BY + 35}"
              f",drawbox=x=40:y={BY + 26}:w=6:h=46:color=0xff2e88:t=fill")
    f += ",format=yuv420p[v]"
    run(*inp, "-filter_complex", f, "-map", "[v]", "-frames:v", str(n), "-r", str(FPS),
        "-c:v", "libx264", "-preset", "medium", "-crf", "15", str(out))
    return out, n / FPS


def main():
    seq = COLD + A + B
    shots, t, ev, starts = [], 0.0, [], []
    for i, s in enumerate(seq):
        p, d = shot(i, *s, shake=(s[0] == "F"))
        shots.append(p); starts.append(t)
        if s[0] != "T":
            ev.append((t, s[1], s[2], d))
        t += d
    total = t
    cold = COLD[0][3]
    flash_at = [cold, cold + sum(s[3] for s in A), total - B[-1][3]]
    lst = W / "list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in shots))
    run("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(W / "cat.mp4"))
    fl = ",".join(f"eq=brightness='if(between(t,{a:.3f},{a + 0.12:.3f}),0.7*(1-(t-{a:.3f})/0.12),0)':eval=frame" for a in flash_at)
    run("-i", str(W / "cat.mp4"), "-vf", fl + ",format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "15",
        "-r", str(FPS), str(W / "video.mp4"))
    # sound: cold-open scream alone, then the trailer song (two parts joined on a beat), dipped under every streamer
    la, lb = sum(s[3] for s in A), sum(s[3] for s in B)
    ins = ["-ss", "3.0", "-t", f"{la + 0.1}", "-i", str(TR), "-ss", "69.9", "-t", f"{lb}", "-i", str(TR)]
    ms0 = int(cold * 1000)
    flt = (f"[0:a]aresample=48000[a0];[1:a]aresample=48000[a1];[a0][a1]acrossfade=d=0.1:c1=tri:c2=tri,"
           f"afade=t=in:d=0.05,adelay={ms0}|{ms0}[song];")
    duck = "+".join(f"between(t,{a - 0.05:.2f},{a + d + 0.05:.2f})" for a, _, _, d in ev if a > 0.1)
    flt += f"[song]volume='if({duck},0.25,1)':eval=frame[sd];"
    mix = ["[sd]"]
    for k, (a, name, ss, d) in enumerate(ev):
        ins += ["-ss", str(ss), "-t", str(d), "-i", src(name)]
        ms = int(a * 1000)
        flt += (f"[{k + 2}:a]aresample=48000,highpass=f=80,acompressor=threshold=-22dB:ratio=3:attack=5:release=80,"
                f"dynaudnorm=f=100:g=5,volume=1.35,afade=t=in:d=0.02,afade=t=out:st={max(0.05, d - 0.06):.2f}:d=0.06,"
                f"adelay={ms}|{ms}[v{k}];")
        mix.append(f"[v{k}]")
    flt += (f"{''.join(mix)}amix=inputs={len(mix)}:duration=longest:normalize=0,alimiter=limit=0.95,"
            f"aresample=48000,asetpts=N/SR/TB,atrim=0:{total:.3f},afade=t=out:st={total - 0.7:.3f}:d=0.7[a]")
    run(*ins, "-filter_complex", flt, "-map", "[a]", "-t", f"{total:.3f}", str(W / "audio.wav"))
    out = T / "GTA6_launch_day_edit_v2.mp4"
    run("-i", str(W / "video.mp4"), "-i", str(W / "audio.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
        "-preset", "slow", "-b:v", "17M", "-maxrate", "21M", "-bufsize", "34M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "256k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(out))
    print("done", out, round(total, 2), "s")


if __name__ == "__main__":
    main()
