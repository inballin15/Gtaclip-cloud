"""3 thumbnails (1280x720) for "Every Streamer's First GTA 6 Reaction" from REAL webcam frames (no AI faces).
A: five screaming faces over the trailer sunset, "FIRST REACTIONS". B: Speed huge + VI logo, "HE LOST IT".
C: xQc close-up, "A MASTERPIECE?". Run after reactions_long.py's inputs exist. -> /tmp/lv/out/thumb_A/B/C.jpg"""
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
ANTON = str(ROOT / "fonts" / "Anton-Regular.ttf")
C, TR, OUT = Path("/tmp/lv/c"), Path("/tmp/tr/trailer.mp4"), Path("/tmp/lv/out")
PINK = (255, 46, 136)
CAMS = {"ishowspeed_clip_01": (0.028, 0.4141, 0.1487, 0.2351), "lacy_clip_00": (0.0, 0.0, 0.30, 0.30),
        "jynxzi_clip_03": (0.0, 0.58, 0.33, 0.42), "kaicenat_clip_00": (0.0023, 0.4056, 0.1977, 0.215),
        "xqc_clip_05": (0.0, 0.0, 0.17, 0.225)}
PEAK = {"ishowspeed_clip_01": 9.95, "lacy_clip_00": 5.2, "jynxzi_clip_03": 7.0, "kaicenat_clip_00": 2.6, "xqc_clip_05": 6.4}


def frame(src, t, out):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-i", str(src), "-frames:v", "1", str(out)], check=True)
    return Image.open(out).convert("RGB")


def face(k):
    src = next(C.glob(k + "_*.mp4"))
    im = frame(src, PEAK[k], OUT / f"tf_{k}.png").resize((1920, 1080))
    x, y, w, h = CAMS[k]
    f = im.crop((int(x * 1920), int(y * 1080), int((x + w) * 1920), int((y + h) * 1080)))
    f = ImageEnhance.Contrast(ImageEnhance.Color(f).enhance(1.25)).enhance(1.12)
    return f.filter(ImageFilter.UnsharpMask(3, 80, 2))


def cover(im, w, h):
    s = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * s + 1), int(im.height * s + 1)), Image.LANCZOS)
    return im.crop(((im.width - w) // 2, (im.height - h) // 2, (im.width - w) // 2 + w, (im.height - h) // 2 + h))


def logo(h=300):
    im = frame(TR, 84.2, OUT / "tl.png").crop((150, 62, 456, 298))
    im = im.resize((int(im.width * h / im.height), h), Image.LANCZOS)
    a = np.asarray(im).astype(float)
    al = np.clip((a.max(axis=2) - 18) * 1.6, 0, 255)
    rgb = np.clip(a * 255 / np.maximum(al[..., None], 1), 0, 255)
    return Image.fromarray(np.dstack([rgb, al]).astype(np.uint8), "RGBA")


def text(im, s, xy, size, anchor="mm", bar=True):
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(ANTON, size)
    if bar:
        l, t, r, b = d.textbbox(xy, s, font=f, anchor=anchor)
        d.polygon([(l - 30, t - 14), (r + 40, t - 14), (r + 22, b + 18), (l - 48, b + 18)], fill=PINK)
    d.text(xy, s, font=f, anchor=anchor, fill="white", stroke_width=9, stroke_fill="black")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    sun = ImageEnhance.Brightness(cover(frame(TR, 5.0, OUT / "ts.png"), 1280, 720).filter(ImageFilter.GaussianBlur(3))).enhance(0.8)
    # A
    a = sun.copy()
    ks = ["lacy_clip_00", "jynxzi_clip_03", "ishowspeed_clip_01", "kaicenat_clip_00", "xqc_clip_05"]
    for i, k in enumerate(ks):
        f = cover(face(k), 256, 400)
        a.paste(f, (i * 256, 290))
        ImageDraw.Draw(a).rectangle((i * 256, 290, i * 256 + 255, 689), outline=PINK, width=5)
    text(a, "FIRST REACTIONS", (640, 150), 150)
    a.save(OUT / "thumb_A.jpg", quality=92)
    # B
    b = sun.copy()
    sp = cover(face("ishowspeed_clip_01"), 760, 720)
    b.paste(sp, (0, 0))
    lg = logo(330)
    b.paste(lg, (1280 - lg.width - 60, 70), lg)
    text(b, "HE LOST IT", (1010, 560), 140)
    b.save(OUT / "thumb_B.jpg", quality=92)
    # C
    c = Image.new("RGB", (1280, 720), (12, 18, 48))
    xq = cover(face("xqc_clip_05"), 820, 720)
    c.paste(xq, (460, 0))
    grad = Image.linear_gradient("L").rotate(90).resize((820, 720))
    c.paste(Image.new("RGB", (820, 720), (12, 18, 48)), (460, 0), grad.point(lambda v: max(0, 255 - v * 3)))
    d = ImageDraw.Draw(c)
    f = ImageFont.truetype(ANTON, 130)
    d.text((40, 250), "A", font=f, fill="white", stroke_width=8, stroke_fill="black")
    d.text((40, 390), "MASTERPIECE?", font=f, fill=(255, 214, 0), stroke_width=8, stroke_fill="black")
    c.save(OUT / "thumb_C.jpg", quality=92)


if __name__ == "__main__":
    main()
