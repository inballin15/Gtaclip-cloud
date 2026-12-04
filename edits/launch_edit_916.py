"""RECIPE v2 (Dec 4 2026) - "streamers playing GTA 6 for the first time": Trailer 1 + its song (Love Is a Long Road),
streamers' first reactions, VI logo ending. v2 = cold open on a scream, pinned hook text, bigger picture (1080x810),
big captions, zoom-blur whip into every shot, shake on reactions, flashes on the drops.
Inputs: /tmp/tr/trailer.mp4 (hand-edits branch: inputs/gta6_trailer1.mp4) + /tmp/tr/c/<login>_clip_NN.mp4
(raw-footage release; Actions "best clips" window 2026-11-18:2026-11-20).
SAFETY: the gameplay behind Kai / ohnePixel / Clix / IShowSpeed had nudity -> FACE-ONLY shots. Never show it.
Run: python3 edits/launch_edit_v2.py -> /tmp/tr/GTA6_launch_day_edit_916.mp4 (under 100 MB)
"""
import subprocess
from pathlib import Path

T = Path("/tmp/tr"); C = T / "c"; W = T / "w2"; W.mkdir(exist_ok=True)
FONT = str(Path(__file__).resolve().parent.parent / "fonts" / "Inter-Bold.otf")
FPS, BW, BH = 30, 1080, 1920                # Dec 4: full screen 9:16 (no bars)
BY = 0
CAPY, LOGOY = 1470, 150                     # caption line / the fading logo (inside TikTok's safe area)
TR = T / "trailer.mp4"
HOOK = []   # Dec 4: no top line - the GTA VI logo sits there instead and fades away (see logo_png)

CAM = {"lacy_clip_00": (0.0702, 0.0855, 0.1487, 0.2351), "jynxzi_clip_03": (0.0058, 0.5368, 0.2931, 0.4632),
       "kaicenat_clip_00": (0.0023, 0.4056, 0.1977, 0.3123), "clix_clip_00": (0.0508, 0.0880, 0.1531, 0.2420),
       "ishowspeed_clip_01": (0.0280, 0.4141, 0.1487, 0.2351), "ishowspeed_clip_00": (0.0, 0.43, 0.20, 0.235)}

# (kind, source, start, dur, caption)  T trailer / S streamer frame (safe screens only) / F face only
# Dec 4: every cut on the song's beat. Song part A starts on the beat at 3.24 s (0.511 s beats, 117 bpm),
# part B on the beat at 70.21 s (0.522 s beats). Shot lengths are whole beats; the last shot ends before "COMING 2025".
SA, PA, SB, PB = 3.24, 0.511, 70.21, 0.522
COLD = [("F", "ishowspeed_clip_01", 0.0, 0.9, "AAAH!")]
A = [("T", None, 3.24, 7 * PA, ""), ("S", "lacy_clip_00", 3.9, 6 * PA, "OH MY GOD"), ("T", None, 11.0, 3 * PA, ""),   # Lacy fills the trailer's own pause (9.45-9.8); cut + flash on the drop
     ("S", "jynxzi_clip_03", 4.9, 5 * PA, "GTA 6, COME ON!"), ("T", None, 13.2, 3 * PA, ""),
     ("F", "kaicenat_clip_00", 1.6, 3 * PA, "WHAT THE?!"), ("F", "ishowspeed_clip_00", 3.7, 3 * PA, "NOBODY GET TO SEE MY WIFE"),
     ("W", None, 17.9, 3 * PA, "")]   # W = whole width (its "Rockstar Games presents" text)
B = [("T", None, 70.21, 4 * PB, ""), ("F", "clix_clip_00", 3.0, 4 * PB, "WHAT DID I JUST GET MYSELF INTO"),
     ("T", None, 61.0, 4 * PB, ""), ("F", "ishowspeed_clip_01", 9.7, 2 * PB, "AAAH!"), ("T", None, 66.0, 3 * PB, ""),
     ("T", None, 77.0, 3 * PB, ""), ("L", None, 80.13, 8 * PB, "")]   # ends 84.31 - "COMING 2025" shows from ~84.6
NAMES = {"lacy": "LACY", "jynxzi": "JYNXZI", "kaicenat": "KAI CENAT", "clix": "CLIX", "ishowspeed": "ISHOWSPEED"}


def run(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)


def src(name):
    return str(next(C.glob(name + "*.mp4")))


def esc(s):
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace(",", "\\,")


def logo_png():
    """The VI logo from the trailer's last shot (84.2 s), black keyed out (alpha = brightness), 300 px tall."""
    from PIL import Image
    import numpy as np
    run("-ss", "84.2", "-i", str(TR), "-frames:v", "1", str(W / "logo_src.png"))
    im = Image.open(W / "logo_src.png").convert("RGB").crop((150, 62, 456, 298))
    im = im.resize((int(im.width * 300 / im.height), 300), Image.LANCZOS)
    a = np.asarray(im).astype(float)
    alpha = np.clip((a.max(axis=2) - 18) * 1.6, 0, 255)
    rgb = np.clip(a * 255 / np.maximum(alpha[..., None], 1), 0, 255)     # un-premultiply so the glow stays bright
    out = np.dstack([rgb, alpha]).astype(np.uint8)
    Image.fromarray(out, "RGBA").save(W / "logo.png")
    return W / "logo.png"


def shot(i, kind, name, ss, d, cap, hook=True, shake=False):
    out = W / f"v{i:02d}.mp4"
    n = int(round(d * FPS))
    # zoom-blur whip in (first 4 frames 1.22 -> 1.0) then a slow push (trailer) or settle (streamers)
    push = "0.05*n/%d" % n if kind in ("T", "W", "L") else "0"
    z = f"(1+0.22*pow(max(0,1-n/4),2)+{push})"
    zoom = f"scale=w='trunc({BW}*{z}/2)*2+16':h='trunc({BH}*{z}/2)*2+16':eval=frame"
    sx = "8*sin(n*2.3)*max(0,1-n/10)" if shake else "0"
    sy = "6*cos(n*1.9)*max(0,1-n/10)" if shake else "0"
    cropz = f"crop={BW}:{BH}:x='(iw-{BW})/2+{sx}':y='(ih-{BH})/2+{sy}'"
    blur = "gblur=sigma=14:enable='lt(n,2)',gblur=sigma=5:enable='between(n,2,3)'"
    if kind == "T":
        inp = ["-ss", f"{ss}", "-t", f"{d}", "-i", str(TR)]
        f = (f"[0:v]fps={FPS},crop=ih*9/16:ih,scale={BW}:{BH}:flags=lanczos,hqdn3d=2:2:4:4,unsharp=7:7:1.0:5:5:0.4,"
             f"{zoom},{cropz},{blur},setsar=1[b]")
    elif kind in ("W", "L"):   # whole trailer width: centred text / the logo (L: logo big on black)
        inp = ["-ss", f"{ss}", "-t", f"{d}", "-i", str(TR)]
        if kind == "L":
            f = (f"[0:v]fps={FPS},scale=1920:1080:flags=lanczos,crop={BW}:1080,unsharp=5:5:0.6[lg];"
                 f"color=black:s={BW}x{BH}:r={FPS}:d={d}[k];[k][lg]overlay=0:(H-h)/2:shortest=1,{zoom},{cropz},setsar=1[b]")
        else:
            f = (f"[0:v]fps={FPS},split[w1][w2];[w1]crop=ih*9/16:ih,scale={BW}:{BH},boxblur=30:2,eq=brightness=-0.3[bg];"
                 f"[w2]scale={BW}:-2:flags=lanczos,unsharp=5:5:0.7[fg];[bg][fg]overlay=0:(H-h)/2,{zoom},{cropz},{blur},setsar=1[b]")
    elif kind == "S":   # their screen on top (safe start screens only), their face big underneath
        x, y, w, h = CAM[name]
        inp = ["-ss", f"{ss}", "-t", f"{d}", "-i", src(name)]
        f = (f"[0:v]fps={FPS},split=3[s1][s2][s3];[s1]scale=-2:{BH},crop={BW}:{BH},boxblur=30:2,eq=brightness=-0.25[bg];"
             f"[s2]scale={BW}:608:flags=lanczos,unsharp=5:5:0.6[top];"
             f"[s3]crop=iw*{w}:ih*{h}:iw*{x}:ih*{y},hqdn3d=1.5:1.5:3:3,scale={BW}:-2:flags=lanczos,unsharp=5:5:0.9:3:3:0.4,"
             f"colorbalance=rs=0.04:bs=-0.03:rh=0.03:bh=-0.04,crop={BW}:'min(ih,1060)'[face];"
             f"[bg][top]overlay=0:250[t1];[t1][face]overlay=0:880,{zoom},{cropz},{blur},setsar=1[b]")
    else:               # face only, as big as fits, on a blurred copy of itself
        x, y, w, h = CAM[name]
        px, py = w * 0.08, h * 0.08            # Dec 4: a little room around the webcam (heads weren't cut tight)
        x, y = max(0.0, x - px), max(0.0, y - py)
        w, h = min(1 - x, w + 2 * px), min(1 - y, h + 2 * py)
        inp = ["-ss", f"{ss}", "-t", f"{d}", "-i", src(name)]
        f = (f"[0:v]fps={FPS},crop=iw*{w:.4f}:ih*{h:.4f}:iw*{x:.4f}:ih*{y:.4f},hqdn3d=1.5:1.5:3:3,split[c1][c2];"
             f"[c1]scale=-2:{BH},crop={BW}:{BH},boxblur=30:2,eq=brightness=-0.22:saturation=0.8[bg];"
             f"[c2]scale={BW}:-2:flags=lanczos,unsharp=5:5:0.9:3:3:0.4,"
             f"colorbalance=rs=0.04:bs=-0.03:rh=0.03:bh=-0.04,eq=contrast=1.06:gamma=0.97[fg];[bg][fg]overlay=0:(H-h)/2,"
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
              f":x=(w-text_w)/2:y={CAPY}:alpha='min(1,t/0.08)'")
    f += ",format=yuv420p[v]"
    run(*inp, "-filter_complex", f, "-map", "[v]", "-frames:v", str(n), "-r", str(FPS),
        "-c:v", "libx264", "-preset", "medium", "-crf", "15", str(out))
    return out, n / FPS


def main():
    seq = COLD + A + B
    shots, t, ev, starts = [], 0.0, [], []
    ends, acc = [], 0.0
    for s_ in seq:
        acc += s_[3]; ends.append(round(acc * FPS))
    for i, s in enumerate(seq):
        nfr = ends[i] - (ends[i - 1] if i else 0)          # frame-exact: no drift against the beat
        s = (s[0], s[1], s[2], nfr / FPS, s[4])
        p, d = shot(i, *s, shake=(s[0] == "F"))
        shots.append(p); starts.append(t)
        if s[0] not in ("T", "W", "L"):
            ev.append((t, s[1], s[2], d))
        t += d
    total = t
    cold = COLD[0][3]
    flash_at = [cold, starts[3], cold + sum(s[3] for s in A), total - B[-1][3]]   # + the drop after Lacy
    lst = W / "list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in shots))
    run("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(W / "cat.mp4"))
    fl = ",".join(f"eq=brightness='if(between(t,{a:.3f},{a + 0.12:.3f}),0.7*(1-(t-{a:.3f})/0.12),0)':eval=frame" for a in flash_at)
    # the VI logo above the picture from the first frame, fading out until the big logo returns at the end
    lg = logo_png(); ls_ = total - B[-1][3]
    run("-i", str(W / "cat.mp4"), "-loop", "1", "-framerate", str(FPS), "-i", str(lg), "-filter_complex",
        f"[1:v]format=rgba,fade=t=out:st=0.6:d={ls_ - 0.6:.2f}:alpha=1[lg];[0:v][lg]overlay=(W-w)/2:{LOGOY}:shortest=1,"
        + fl + ",format=yuv420p[v]", "-map", "[v]", "-c:v", "libx264", "-preset", "medium", "-crf", "15",
        "-r", str(FPS), str(W / "video.mp4"))
    # sound: cold-open scream alone, then the trailer song (two parts joined on a beat), dipped under every streamer
    la, lb = sum(s[3] for s in A), sum(s[3] for s in B)
    ins = ["-ss", f"{SA}", "-t", f"{la + 0.1}", "-i", str(TR), "-ss", f"{SB}", "-t", f"{lb}", "-i", str(TR)]
    ms0 = int(cold * 1000)
    flt = (f"[0:a]aresample=48000[a0];[1:a]aresample=48000[a1];[a0][a1]acrossfade=d=0.1:c1=tri:c2=tri,"
           f"afade=t=in:d=0.05,adelay={ms0}|{ms0}[song];")
    # Dec 4: smooth dip (ramps 0.12 s, never below 35 %) - the hard dip + voice fade left a silent hole after Lacy
    tz = "+".join(f"clip(min((t-{a - 0.12:.3f})/0.12,({a + d + 0.08:.3f}-t)/0.12),0,1)" for a, _, _, d in ev if a > 0.1)
    flt += f"[song]volume='1-0.65*min(1,{tz})':eval=frame[sd];"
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
    out = T / "GTA6_launch_day_edit_916.mp4"
    run("-i", str(W / "video.mp4"), "-i", str(W / "audio.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "libx264",
        "-preset", "slow", "-b:v", "17M", "-maxrate", "21M", "-bufsize", "34M", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "256k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(out))
    print("done", out, round(total, 2), "s")


if __name__ == "__main__":
    main()
