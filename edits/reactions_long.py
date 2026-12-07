"""Long-form: "Every Streamer's First GTA 6 Reaction" (~8 min, 1920x1080). Playbook section 4, Dec 7 2026.

Animated: whip-blur in on every cut, zoom punches + shake on shouted words, chapter cards that pop in, a streamer tag,
exact karaoke subtitles (long-form rule), a 5-face finale, the VUSI outro. Clips whose game footage shows nudity are
FACE ONLY (webcam on a blurred copy of itself, never more than 3x). VO slots are left as quiet gameplay b-roll with a
low trailer-music bed: the creator records his own voice over them (lines + times are printed / saved as vo_sheet.txt).

Inputs: /tmp/lv/c/<clip files from the raw-footage release>, /tmp/lv/words.json (word timings), /tmp/tr/trailer.mp4.
Run: python3 edits/reactions_long.py  -> /tmp/lv/out/GTA6_first_reactions.mp4 (+ _small.mp4 under 100 MB)
"""
import json
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "fonts"
C = Path("/tmp/lv/c")
OUT = Path("/tmp/lv/out")
TR = Path("/tmp/tr/trailer.mp4")
FPS = 30
WORDS = json.loads(Path("/tmp/lv/words.json").read_text())
GRADE = "eq=contrast=1.06:saturation=1.12:gamma=0.98,vignette=PI/6"
ENC = ["-c:v", "libx264", "-crf", "21", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]

CAMS = {"ishowspeed_clip_00": (0.0, 0.452, 0.180, 0.176), "ishowspeed_clip_01": (0.028, 0.4141, 0.1487, 0.2351),
        "ishowspeed_clip_02": (0.0, 0.425, 0.2, 0.225), "ishowspeed_clip_03": (0.0, 0.425, 0.2, 0.225),
        "jynxzi_clip_00": (0.70, 0.58, 0.30, 0.42), "jynxzi_clip_01": (0.70, 0.58, 0.30, 0.42),
        "jynxzi_clip_02": (0.70, 0.58, 0.30, 0.42), "jynxzi_clip_03": (0.0, 0.58, 0.33, 0.42),
        "kaicenat_clip_00": (0.0023, 0.4056, 0.1977, 0.215), "kaicenat_clip_02": (0.0, 0.405, 0.2, 0.215),
        "kaicenat_clip_03": (0.0, 0.405, 0.2, 0.215), "kaicenat_clip_01": (0.0, 0.39, 0.2, 0.21), "lacy_clip_00": (0.0, 0.0, 0.30, 0.30),
        "xqc_clip_05": (0.0, 0.0, 0.17, 0.225), "xqc_clip_00": (0.0, 0.0, 0.17, 0.225)}

# ("vo", text, dur, broll_clip, broll_ss) | ("card", title, sub) | ("full"/"face", clip, ss, dur, tag) | ("grid",) | ("outro",)
PLAN = [
    ("face", "ishowspeed_clip_01", 9.7, 1.4, ""),
    ("vo", "Thirteen years after GTA 5, the biggest streamers on the internet finally pressed play on GTA 6. One of them "
           "could not stop screaming. One called it a masterpiece, and then roasted it. And one reaction at the end beat "
           "all of them.", 16, "lacy_clip_02", 0),
    ("card", "EVERY STREAMER'S FIRST GTA 6 REACTION", ""),
    ("vo", "When the game dropped, everyone went live at once. I went through their first hours so you don't have to. "
           "Let's start with Lacy.", 9, "xqc_clip_03", 0),
    ("card", "LACY", "CHAPTER 1"),
    ("full", "lacy_clip_00", 0.5, 11.7, "LACY"), ("full", "lacy_clip_02", 0.0, 14.5, "LACY"),
    ("full", "lacy_clip_03", 6.0, 17.0, "LACY"), ("full", "lacy_clip_01", 0.0, 7.9, "LACY"),
    ("vo", "Lacy was loud. But Jynxzi doesn't even play GTA, and somehow he went even harder.", 7, "lacy_clip_02", 15),
    ("card", "JYNXZI", "CHAPTER 2"),
    ("full", "jynxzi_clip_03", 2.4, 12.3, "JYNXZI"), ("face", "jynxzi_clip_01", 0.0, 29.0, "JYNXZI"),
    ("face", "jynxzi_clip_00", 0.0, 5.2, "JYNXZI"), ("face", "jynxzi_clip_02", 13.0, 17.0, "JYNXZI"),
    ("vo", "Next up, Kai Cenat. Watch his face the second it starts.", 5, "xqc_clip_02", 0),
    ("card", "KAI CENAT", "CHAPTER 3"),
    ("face", "kaicenat_clip_00", 0.0, 11.2, "KAI CENAT"), ("face", "kaicenat_clip_02", 0.0, 6.6, "KAI CENAT"),
    ("face", "kaicenat_clip_03", 0.0, 17.7, "KAI CENAT"), ("face", "kaicenat_clip_01", 0.0, 15.0, "KAI CENAT"),
    ("vo", "So far it's all hype. Next is the one streamer who actually reviewed the game, and his verdict was not what "
           "anyone expected.", 8, "xqc_clip_03", 30),
    ("card", "XQC", "CHAPTER 4"),
    ("face", "xqc_clip_05", 0.0, 60.0, "XQC"), ("face", "xqc_clip_00", 0.0, 33.6, "XQC"),
    ("full", "xqc_clip_03", 27.0, 30.0, "XQC"), ("full", "xqc_clip_01", 0.0, 12.0, "XQC"),
    ("vo", "If you want the best moments from every stream without watching eight hours, subscribe. New recaps every "
           "week.", 7, "xqc_clip_02", 20),
    ("card", "SPEED", "CHAPTER 5"),
    ("face", "ishowspeed_clip_01", 0.0, 15.9, "SPEED"), ("face", "ishowspeed_clip_00", 0.0, 15.0, "SPEED"),
    ("face", "ishowspeed_clip_02", 0.0, 11.9, "SPEED"), ("face", "ishowspeed_clip_03", 0.0, 28.9, "SPEED"),
    ("vo", "One last thing. Here are all five, side by side, at their loudest.", 5, "lacy_clip_02", 22),
    ("grid",),
    ("vo", "My pick for the best reaction is Speed, and it's not close. Tell me yours in the comments. Next week: the "
           "biggest GTA 6 fails on stream.", 9, "xqc_clip_03", 40),
    ("outro",),
]
GRID = [("lacy_clip_00", 1.9), ("jynxzi_clip_03", 3.8), ("kaicenat_clip_00", 0.0), ("ishowspeed_clip_01", 6.8),
        ("xqc_clip_05", 3.4)]


def run(*a):
    r = subprocess.run(a, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr[-1500:])


def src(key):
    return next(C.glob(key + "_*.mp4"))


def words(key, ss, dur):
    w = WORDS.get(src(key).name, [])
    return [(a - ss, b - ss, t) for a, b, t in w if a >= ss - 0.05 and a < ss + dur - 0.1]


def punches_for(ws):
    out = []
    for a, _, t in ws:
        if ("!" in t or (t.isupper() and len(t) > 2)) and (not out or a - out[-1] > 1.2):
            out.append(round(max(0.0, a), 2))
    return out


def motion(punches, base=""):
    z = "1+0.12*max(0,1-t/0.14)" + "".join(f"+0.06*exp(-(t-{p})*7)*gte(t,{p})" for p in punches) + base
    sh = "+".join(f"exp(-(t-{p})*9)*gte(t,{p})" for p in punches) or "0"
    return (f"scale=w='trunc(1920*({z})/2)*2+20':h='trunc(1080*({z})/2)*2+12':eval=frame,"
            f"crop=1920:1080:x='(iw-1920)/2+12*sin(t*83)*({sh})':y='(ih-1080)/2+8*cos(t*71)*({sh})',"
            "gblur=sigma=16:enable='lt(t,0.08)',"
            + "".join(f"eq=brightness='if(between(t,{p},{p + 0.1}),0.35*(1-(t-{p})/0.1),0)':eval=frame," for p in punches[:6]))


def seg_full(key, ss, dur, out):
    p = punches_for(words(key, ss, dur))
    fc = (f"[0:v]fps={FPS},scale=1920:1080:flags=lanczos,{motion(p)}{GRADE}[v];"
          f"[0:a]aresample=48000,loudnorm=I=-16:TP=-1.5,apad,atrim=0:{dur}[a]")
    run("ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(dur), "-i", str(src(key)), "-filter_complex", fc,
        "-map", "[v]", "-map", "[a]", "-t", str(dur), *ENC, str(out))


def seg_face(key, ss, dur, out):
    x, y, w, h = CAMS[key]
    pw, ph = w * 0.03, h * 0.03
    x, y = max(0.0, x + pw), max(0.0, y + ph)
    w, h = min(1 - x, w - 2 * pw), min(1 - y, h - 2 * ph)   # a hair inside the box: no game pixels at the edges
    hp = min(900, int(3 * h * 1080)) // 2 * 2                 # never more than 3x
    p = punches_for(words(key, ss, dur))
    fc = (f"[0:v]fps={FPS},crop=iw*{w:.4f}:ih*{h:.4f}:iw*{x:.4f}:ih*{y:.4f},split[a][b];"
          "[a]scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,gblur=sigma=40,eq=brightness=-0.25[bg];"
          f"[b]scale=-2:{hp}:flags=lanczos,unsharp=5:5:0.5[f];[bg][f]overlay=(W-w)/2:(H-h)/2-20,"
          f"{motion(p)}{GRADE}[v];"
          f"[0:a]aresample=48000,loudnorm=I=-16:TP=-1.5,apad,atrim=0:{dur}[a]")
    run("ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(dur), "-i", str(src(key)), "-filter_complex", fc,
        "-map", "[v]", "-map", "[a]", "-t", str(dur), *ENC, str(out))


def seg_broll(key, ss, dur, out, blur=0, tss=0.0):
    """Quiet gameplay with a slow push-in (VO goes here), clip at 10% + a low bed from the trailer song."""
    fc = (f"[0:v]fps={FPS},scale=1920:1080:flags=lanczos,"
          f"scale=w='trunc(1920*(1+0.06*t/{dur})/2)*2+4':h='trunc(1080*(1+0.06*t/{dur})/2)*2+4':eval=frame,"
          f"crop=1920:1080,{'gblur=sigma=%d,' % blur if blur else ''}eq=brightness=-0.08:saturation=0.9,{GRADE}[v];"
          f"[0:a]aresample=48000,volume=0.10,apad,atrim=0:{dur}[ca];"
          f"[1:a]aresample=48000,volume=0.22,afade=in:d=0.6,afade=out:st={dur - 0.6}:d=0.6,apad,atrim=0:{dur}[m];"
          "[ca][m]amix=inputs=2:normalize=0[a]")
    run("ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-t", str(dur), "-stream_loop", "-1", "-i", str(src(key)),
        "-ss", str(tss), "-i", str(TR), "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", str(dur), *ENC, str(out))


def seg_grid(out, dur=10.5):
    ins = ["-ss", "3.24", "-t", str(dur), "-i", str(TR)]
    for k, ss in GRID:
        ins += ["-ss", str(ss), "-t", str(dur), "-i", str(src(k))]
    tiles = [(0, 0, 640, 540), (640, 0, 640, 540), (1280, 0, 640, 540), (0, 540, 960, 540), (960, 540, 960, 540)]
    fc = "color=black:s=1920x1080:r=30,trim=0:%s[s0];" % dur
    last = "s0"
    for i, ((k, _), (tx, ty, tw, th)) in enumerate(zip(GRID, tiles)):
        x, y, w, h = CAMS[k]
        fc += (f"[{i + 1}:v]fps={FPS},crop=iw*{w:.4f}:ih*{h:.4f}:iw*{x:.4f}:ih*{y:.4f},"
               f"scale={tw}:{th}:force_original_aspect_ratio=increase:flags=lanczos,crop={tw}:{th},"
               f"drawbox=x=0:y=0:w={tw}:h={th}:color=0xFF2E88:t=4[f{i}];[{last}][f{i}]overlay={tx}:{ty}[s{i + 1}];")
        last = f"s{i + 1}"
    fc += (f"[{last}]{motion([3.0, 7.2])}{GRADE}[v];[0:a]aresample=48000,volume=0.9[m];"
           + "".join(f"[{i + 1}:a]aresample=48000,loudnorm=I=-20,volume=0.5[r{i}];" for i in range(len(GRID)))
           + "[m]" + "".join(f"[r{i}]" for i in range(len(GRID)))
           + f"amix=inputs={len(GRID) + 1}:normalize=0:duration=first,alimiter=limit=0.9,apad,atrim=0:{dur}[a]")
    run("ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-t", str(dur),
        *ENC, str(out))
    return dur


def seg_outro(out, dur=3.2):
    d = OUT / "outro"
    d.mkdir(parents=True, exist_ok=True)
    fonts = ["Anton-Regular.ttf", "Cardo-Bold.ttf", "Inter-Bold.otf", "Anton-Regular.ttf", "Inter-SemiBold.otf"]
    for k in range(int(dur * FPS)):
        t = k / FPS
        fi = int(t / 0.2)
        size = int(190 * (1 + 0.12 * max(0.0, 1 - t / 0.25) ** 2))
        f = ImageFont.truetype(str(FONTS / fonts[fi % len(fonts)]), size)
        m = Image.new("L", (1920, 1080), 0)
        ImageDraw.Draw(m).text((960, 540), "V U S I", font=f, anchor="mm", fill=255)
        glow = m.filter(ImageFilter.GaussianBlur(22)).point(lambda v: int(v * 0.6))
        sp = 9 if (t - fi * 0.2) < 0.06 else 0
        chans = [Image.new("L", (1920, 1080), 0) for _ in range(3)]
        for ch, dx in zip(chans, (-sp, 0, sp)):
            ch.paste(255, (dx, 0), glow)
            ch.paste(255, (dx, 0), m)
        im = Image.merge("RGB", chans)
        fade = min(1.0, t / 0.12, max(0.0, (dur - t) / 0.35))
        if fade < 1:
            im = Image.blend(Image.new("RGB", im.size, "white" if t < 0.12 else "black"), im, fade)
        im.save(d / f"{k:04d}.png")
    run("ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(d / "%04d.png"), "-f", "lavfi", "-t", str(dur),
        "-i", "anullsrc=r=48000:cl=stereo", "-vf", "noise=alls=6:allf=t", "-t", str(dur), *ENC, str(out))
    return dur


def ts(s):
    return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


def ass_header():
    return ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1920\nPlayResY: 1080\nWrapStyle: 2\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
            "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
            "MarginR, MarginV, Encoding\n"
            "Style: Sub,Inter,58,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,0,0,1,5,2,2,80,80,70,1\n"
            "Style: Card,Anton,150,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,2,0,1,6,0,5,60,60,0,1\n"
            "Style: Chap,Inter,44,&H00882EFF,&H00882EFF,&H00000000,&H00000000,-1,0,0,0,100,100,8,0,1,3,0,5,60,60,0,1\n"
            "Style: Tag,Anton,54,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00882EFF,0,0,0,0,100,100,1,0,3,10,0,7,40,40,40,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")


def sub_lines(ws, t0):
    """Exact words, 2-6 per line, the spoken word fills pink (karaoke)."""
    ev, cur = [], []
    def flush():
        if not cur:
            return
        a, b = cur[0][0], cur[-1][1] + 0.25
        parts = "".join(f"{{\\kf{max(1, int((w[1] - w[0]) * 100))}}}{w[2]} " for w in cur)
        ev.append(f"Dialogue: 1,{ts(t0 + a)},{ts(t0 + b)},Sub,,0,0,0,,{{\\1c&H00882EFF&\\2c&H00FFFFFF&\\fad(60,60)}}{parts.strip()}")
    for w in ws:
        if w[0] < 0:
            continue
        if cur and (len(cur) >= 6 or w[0] - cur[-1][1] > 0.7 or cur[-1][2][-1:] in ".?!"):
            flush(); cur = []
        cur.append(w)
    flush()
    return ev


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    parts, ev, vo, t, i = [], [], [], 0.0, 0
    last_tag = None
    for step in PLAN:
        f = OUT / f"p{i:02d}.mp4"
        kind = step[0]
        if kind in ("full", "face"):
            _, key, ss, dur, tag = step
            if not f.exists():
                (seg_full if kind == "full" else seg_face)(key, ss, dur, f)
            ev += sub_lines(words(key, ss, dur), t)
            if tag and tag != last_tag:
                ev.append(f"Dialogue: 2,{ts(t + 0.2)},{ts(t + 4.2)},Tag,,0,0,0,,{{\\move(-300,40,40,40,0,260)\\fad(0,300)}}{tag}")
            last_tag = tag or last_tag
        elif kind == "vo":
            _, text, dur, key, ss = step
            if not f.exists():
                seg_broll(key, ss, dur, f, tss=(17.0 + 5 * i) % 60)
            vo.append(f"{ts(t)[2:10]} - {ts(t + dur)[2:10]}  ({dur}s)  {text}")
        elif kind == "card":
            _, title, sub = step
            dur = 2.6
            if not f.exists():
                seg_broll("lacy_clip_02", 3 + i, dur, f, blur=30, tss=40)
            ev.append(f"Dialogue: 3,{ts(t)},{ts(t + dur)},Card,,0,0,0,,{{\\fad(80,200)\\fscx135\\fscy135\\t(0,260,\\fscx100\\fscy100)\\blur3\\t(0,200,\\blur0)}}{title}")
            if sub:
                ev.append(f"Dialogue: 3,{ts(t + 0.15)},{ts(t + dur)},Chap,,0,0,0,,{{\\fad(150,200)\\pos(960,410)}}{sub}")
        elif kind == "grid":
            dur = 10.5
            if not f.exists():
                seg_grid(f, dur)
            ev.append(f"Dialogue: 3,{ts(t + 0.1)},{ts(t + 3)},Card,,0,0,0,,{{\\fs110\\pos(960,540)\\fad(100,250)\\fscx130\\fscy130\\t(0,240,\\fscx100\\fscy100)}}SIDE BY SIDE")
        else:
            dur = 3.2
            if not f.exists():
                seg_outro(f, dur)
        parts.append(f)
        t += dur
        i += 1
        print(f"{i}/{len(PLAN)} {kind} -> {t:.1f}s", flush=True)
    (OUT / "subs.ass").write_text(ass_header() + "\n".join(ev) + "\n")
    (OUT / "vo_sheet.txt").write_text("VOICEOVER - read each line over the quiet b-roll at these times\n\n" + "\n\n".join(vo) + "\n")
    (OUT / "list.txt").write_text("".join(f"file '{p}'\n" for p in parts))
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(OUT / "list.txt"), "-c", "copy",
        str(OUT / "joined.mp4"))
    vf = f"ass={OUT / 'subs.ass'}:fontsdir={FONTS}"
    run("ffmpeg", "-v", "error", "-y", "-i", str(OUT / "joined.mp4"), "-vf", vf, "-c:v", "libx264", "-crf", "20", "-maxrate", "9M", "-bufsize", "18M",
        "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        str(OUT / "GTA6_first_reactions.mp4"))
    br = int((95 * 8e6 / t) - 160e3)
    run("ffmpeg", "-v", "error", "-y", "-i", str(OUT / "GTA6_first_reactions.mp4"), "-c:v", "libx264", "-b:v", str(br),
        "-maxrate", str(int(br * 1.5)), "-bufsize", str(br * 2), "-preset", "medium", "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart", str(OUT / "GTA6_first_reactions_small.mp4"))
    print(f"done {t:.1f}s")


if __name__ == "__main__":
    main()
