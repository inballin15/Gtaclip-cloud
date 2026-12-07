"""5 looping Shorts from the GTA 6 launch-day footage (Playbook section 7, Dec 7 2026).

Layout: streamer's webcam on top (y 120-980), their screen below (980-1588), blurred frame behind, so nothing important
sits under TikTok's top bar or the caption/buttons. Animated: whip-blur in on every cut, zoom punches + shake on the
loud moments, white flashes, an animated hook (pink bar slides in, words pop) in the seam, film grain + grade.
No subtitles, no emoji (Shorts rules). Each one ends right before its first frame so the replay is seamless.

Inputs: /tmp/tr/c/<clip>.mp4 (raw-footage release, see vusi_setup.sh) and /tmp/tr/trailer.mp4.
Run: python3 edits/loop_shorts.py [n ...]   -> /tmp/ls/short_<n>.mp4
"""
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
ANTON = str(ROOT / "fonts" / "Anton-Regular.ttf")
C = Path("/tmp/tr/c")
TR = Path("/tmp/tr/trailer.mp4")
OUT = Path("/tmp/ls")
FPS = 30
PINK = (255, 46, 136)
# webcam boxes (x, y, w, h as parts of the frame)
CAM = {"xqc_clip_05": (0.0, 0.0, 0.17, 0.225), "kaicenat_clip_00": (0.0023, 0.4056, 0.1977, 0.3123),
       "ishowspeed_clip_01": (0.0280, 0.4141, 0.1487, 0.2351), "ishowspeed_clip_00": (0.0, 0.452, 0.180, 0.176),
       "lacy_clip_00": (0.0, 0.0, 0.30, 0.30), "jynxzi_clip_03": (0.0, 0.58, 0.33, 0.42)}
GRADE = "eq=contrast=1.07:saturation=1.15:gamma=0.97,vignette=PI/5,noise=alls=5:allf=t"

# (hook, [(clip, start, dur, [punch times inside the segment])])
SHORTS = {
    1: ("WHAT MADE HIM SCREAM?",  [("ishowspeed_clip_01", 9.7, 1.4, [0.1]),
                                 ("ishowspeed_clip_00", 3.6, 4.4, [0.2, 2.4]),
                                 ("ishowspeed_clip_01", 0.0, 9.7, [0.0, 4.4, 6.0])]),   # ends just before the scream it opened on
    2: ("HIS HONEST REVIEW", [("xqc_clip_05", 0.0, 7.5, [4.6])]),
    3: ("HE SAW LUCIA", [("lacy_clip_00", 0.5, 10.6, [1.4, 4.4, 5.7, 8.1])]),
    4: ("JYNXZI MEETS GTA 6", [("jynxzi_clip_03", 2.4, 11.6, [2.6, 4.4, 7.0])]),
}
FACE_ONLY = {1}
GRID = (5, "5 STREAMERS. 1 GAME.", 3.24, 10.5,   # trailer from 3.24 s; each face lined up so its big moment hits at 3 s
        [("lacy_clip_00", 1.9), ("jynxzi_clip_03", 3.8), ("kaicenat_clip_00", 0.0), ("ishowspeed_clip_01", 6.8),
         ("xqc_clip_05", 1.6)])


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-1500:])


def hook_frames(text, dur, d):
    """Pink bar slides in, the words pop from 125% to 100%, then a gentle pulse."""
    d.mkdir(parents=True, exist_ok=True)
    W, H = 1080, 300
    base = ImageFont.truetype(ANTON, 104)
    tw = base.getlength(text)
    if tw > 960:
        base = ImageFont.truetype(ANTON, int(104 * 960 / tw)); tw = base.getlength(text)
    for k in range(int(dur * FPS) + 2):
        t = k / FPS
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dr = ImageDraw.Draw(im)
        bw = (tw + 70) * min(1.0, max(0.0, t / 0.22)) ** 0.5
        if bw > 2:   # slanted bar
            x0 = (W - tw - 70) / 2
            dr.polygon([(x0 + 14, 95), (x0 + bw + 14, 95), (x0 + bw - 14, 215), (x0 - 14, 215)], fill=PINK + (235,))
        if t >= 0.08:
            a = min(1.0, (t - 0.08) / 0.3)
            s = 1 + 0.25 * (1 - a) ** 3 + 0.018 * math.sin(2 * math.pi * 1.1 * t)
            f = ImageFont.truetype(ANTON, max(10, int(base.size * s)))
            txt = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            td = ImageDraw.Draw(txt)
            td.text((W / 2, H / 2), text, font=f, anchor="mm", fill=(255, 255, 255, 255), stroke_width=7,
                    stroke_fill=(0, 0, 0, 255))
            sh = txt.split()[3].filter(ImageFilter.GaussianBlur(10)).point(lambda v: int(v * 0.6))
            im.alpha_composite(Image.merge("RGBA", (sh.point(lambda v: 0),) * 3 + (sh,)))
            im.alpha_composite(txt)
        im.save(d / f"{k:04d}.png")


def zoom_expr(punches):
    z = "1+0.16*max(0,1-t/0.16)" + "".join(f"+0.08*exp(-(t-{p})*7)*gte(t,{p})" for p in punches)
    sh = "+".join(f"exp(-(t-{p})*9)*gte(t,{p})" for p in punches) or "0"
    return z, sh


def segment(i, name, ss, dur, punches, out, face_only=False):
    x, y, w, h = CAM[name]
    px, py = w * 0.08, h * 0.08
    x, y = max(0, x - px), max(0, y - py)
    w, h = min(1 - x, w + 2 * px), min(1 - y, h + 2 * py)
    z, sh = zoom_expr(punches)
    FH = 1468 if face_only else 860   # nudity in the game footage -> face only (standing rule)
    fl = ",".join(f"eq=brightness='if(between(t,{p},{p + 0.12}),0.55*(1-(t-{p})/0.12),0)':eval=frame" for p in punches)
    if face_only:   # keep the webcam sharp: its own shape at ~2.8x, centered, blurred copy of the face behind (no game)
        fh = int(1080 * (h * 1080) / (w * 1920)) // 2 * 2
        fy = 120 + (1468 - fh) // 2
        fc = (f"[0:v]fps={FPS},crop=iw*{w:.4f}:ih*{h:.4f}:iw*{x:.4f}:ih*{y:.4f},split[a][b];"
              "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=34,eq=brightness=-0.22[bg];"
              f"[b]scale=1080:{fh}:flags=lanczos,unsharp=5:5:0.6[face];[bg][face]overlay=0:{fy},"
              f"scale=w='trunc(1080*({z})/2)*2+24':h='trunc(1920*({z})/2)*2+24':eval=frame,"
              f"crop=1080:1920:x='(iw-1080)/2+14*sin(t*83)*({sh})':y='(ih-1920)/2+10*cos(t*71)*({sh})',"
              f"gblur=sigma=18:enable='lt(t,0.09)',{fl + ',' if fl else ''}{GRADE},format=yuv420p[v];"
              f"[0:a]aresample=48000,loudnorm=I=-13:TP=-1.5,asetpts=N/SR/TB,atrim=0:{dur}[a]")
        return run("ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(dur), "-i", str(C / f"{name}.mp4"),
                   "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
                   "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(out))
    fc = (f"[0:v]fps={FPS},split=3[a][b][c];"
          "[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,gblur=sigma=28,eq=brightness=-0.18[bg];"
          f"[b]crop=iw*{w:.4f}:ih*{h:.4f}:iw*{x:.4f}:ih*{y:.4f},scale=1080:{FH}:force_original_aspect_ratio=increase:flags=lanczos,"
          f"crop=1080:{FH},unsharp=5:5:0.6[face];"
          + ("[c]nullsink;[bg][face]overlay=0:120," if face_only else
             "[c]scale=1080:608:flags=lanczos[game];[bg][face]overlay=0:120[t1];[t1][game]overlay=0:980,"
             "drawbox=x=0:y=976:w=1080:h=8:color=0xFF2E88@0.95:t=fill,") +
          f"scale=w='trunc(1080*({z})/2)*2+24':h='trunc(1920*({z})/2)*2+24':eval=frame,"
          f"crop=1080:1920:x='(iw-1080)/2+14*sin(t*83)*({sh})':y='(ih-1920)/2+10*cos(t*71)*({sh})',"
          f"gblur=sigma=18:enable='lt(t,0.09)',{fl + ',' if fl else ''}{GRADE},format=yuv420p[v];"
          f"[0:a]aresample=48000,loudnorm=I=-13:TP=-1.5,asetpts=N/SR/TB,atrim=0:{dur}[a]")
    run("ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(dur), "-i", str(C / f"{name}.mp4"),
        "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-crf", "16", "-preset", "medium",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(out))


def grid(out):
    n, hook, tss, dur, faces = GRID
    ins = ["-ss", str(tss), "-t", str(dur), "-i", str(TR)]
    for name, ss in faces:
        ins += ["-ss", str(ss), "-t", str(dur), "-i", str(C / f"{name}.mp4")]
    tiles = [(0, 728, 540, 430), (540, 728, 540, 430), (0, 1158, 360, 430), (360, 1158, 360, 430), (720, 1158, 360, 430)]
    fc = (f"[0:v]fps={FPS},split[ta][tb];[ta]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
          "gblur=sigma=28,eq=brightness=-0.2[bg];[tb]scale=1080:608:flags=lanczos[tr];[bg][tr]overlay=0:120[s0];")
    last = "s0"
    for k, ((name, _), (tx, ty, tw, th)) in enumerate(zip(faces, tiles)):
        x, y, w, h = CAM[name]
        fc += (f"[{k + 1}:v]fps={FPS},crop=iw*{w:.4f}:ih*{h:.4f}:iw*{x:.4f}:ih*{y:.4f},"
               f"scale={tw}:{th}:force_original_aspect_ratio=increase:flags=lanczos,crop={tw}:{th},unsharp=5:5:0.5,"
               f"drawbox=x=0:y=0:w={tw}:h={th}:color=black@0.9:t=4,"
               f"fade=in:st={0.12 * k}:d=0.15:alpha=1,format=yuva420p[f{k}];"
               f"[{last}][f{k}]overlay={tx}:{ty}[s{k + 1}];")
        last = f"s{k + 1}"
    z, sh = zoom_expr([3.0, 7.2])
    fc += (f"[{last}]drawbox=x=0:y=724:w=1080:h=8:color=0xFF2E88@0.95:t=fill,"
           f"scale=w='trunc(1080*({z})/2)*2+24':h='trunc(1920*({z})/2)*2+24':eval=frame,"
           f"crop=1080:1920:x='(iw-1080)/2+14*sin(t*83)*({sh})':y='(ih-1920)/2+10*cos(t*71)*({sh})',"
           "eq=brightness='if(between(t,3,3.12),0.55*(1-(t-3)/0.12),0)':eval=frame,"
           f"gblur=sigma=18:enable='lt(t,0.09)',{GRADE},format=yuv420p[v];"
           "[0:a]aresample=48000,volume=0.9[m];"
           + "".join(f"[{k + 1}:a]aresample=48000,loudnorm=I=-18,volume=0.45[r{k}];" for k in range(len(faces)))
           + "[m]" + "".join(f"[r{k}]" for k in range(len(faces)))
           + f"amix=inputs={len(faces) + 1}:normalize=0:duration=first,alimiter=limit=0.9,atrim=0:{dur}[a]")
    run("ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264",
        "-crf", "16", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", str(out))
    return hook, dur


def finish(n, hook, body, dur, hy=830):
    hd = OUT / f"hook{n}"
    hook_frames(hook, dur, hd)
    run("ffmpeg", "-v", "error", "-y", "-i", str(body), "-framerate", str(FPS), "-i", str(hd / "%04d.png"),
        "-filter_complex", f"[0:v][1:v]overlay=0:{hy}:shortest=0:eof_action=pass,format=yuv420p[v]", "-map", "[v]",
        "-map", "0:a", "-t", f"{dur:.3f}", "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-maxrate", "14M",
        "-bufsize", "28M", "-c:a", "copy", "-movflags", "+faststart", str(OUT / f"short_{n}.mp4"))


def main():
    OUT.mkdir(exist_ok=True)
    want = [int(a) for a in sys.argv[1:]] or [1, 2, 3, 4, 5]
    for n in want:
        if n == 5:
            hook, dur = grid(OUT / "body5.mp4") if not (OUT / "body5.mp4").exists() else (GRID[1], GRID[3])
            finish(5, hook, OUT / "body5.mp4", dur, hy=578)
            print("short 5 done"); continue
        hook, segs = SHORTS[n]
        parts = []
        for i, (name, ss, d, p) in enumerate(segs):
            f = OUT / f"s{n}_{i}.mp4"
            segment(i, name, ss, d, p, f, face_only=(n in FACE_ONLY))
            parts.append(f)
        lst = OUT / f"l{n}.txt"
        lst.write_text("".join(f"file '{p}'\n" for p in parts))
        body = OUT / f"body{n}.mp4"
        run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", str(body))
        finish(n, hook, body, sum(s[2] for s in segs), hy=1290 if n in FACE_ONLY else 830)
        print(f"short {n} done")


if __name__ == "__main__":
    main()
