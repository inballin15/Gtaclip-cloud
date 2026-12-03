"""RECIPE (Dec 3 2026) - the VUSI-style streamer edit Nicholas approved, kept so the next one is one short run.
Quick rebuild: bash edits/vusi_setup.sh && python3 edits/vusi_edit.py  (inputs saved: raw-footage release, edit-audio branch, edits/data).
Steps (a NEW edit): 1) Actions "best clips" (login, count, extra=branch:path of the reference audio, ids=exact clips) -> footage + word timings
2) Actions "separate audio" on the reference audio -> music without the old voice lines
3) edit the plan list (cut times = the reference video's cuts; each shot = source, start, look) and run this script.
Rules he set: audio never drops out, whole facecam always visible, captions never on the VUSI outro, every shot holds the real action.
"""
import json, re, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W = Path("/tmp/claude-0/v10/b"); FONTS = Path("/home/claude/gtaclip-cloud/fonts")
ROBOTO = "/usr/share/fonts/truetype/google-fonts/ofl/roboto/Roboto[wdth,wght].ttf"
BEST = Path("/tmp/claude-0/best"); G = Path("/tmp/claude-0/g")
c = lambda n: str(next(BEST.glob(f"clip_{n:02d}_*.mp4")))
GRAN, AIR, STORE, POOL = "/tmp/claude-0/n/granny.mp4", str(G / "vod2945368698_6585_6615.mp4"), str(G / "vod2945368698_11025_11115.mp4"), str(G / "vod2946220229_18735_18775.mp4")
AUDIO = "/tmp/claude-0/ref/ref_audio.wav"
ROB = "/tmp/claude-0/best/pick_PlainVainBisonCopyThis-yjsGF-3aQPwyeMa7.mp4"
PY = 420
def run(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
_sz = {}
def size(f):
    if f not in _sz:
        o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height", "-of", "csv=p=0", f], capture_output=True, text=True).stdout
        _sz[f] = tuple(int(v) for v in o.strip().split(",")[:2])
    return _sz[f]

COLOR = ("hqdn3d=1.2:1.2:3:3,eq=brightness=0.04:contrast=1.14:saturation=0.9:gamma=1.12,"
         "colorbalance=rs=0.03:bs=-0.04:rh=0.05:gh=0.02:bh=-0.05,unsharp=13:13:0.45:13:13:0.0")
BW = "hqdn3d=1.2:1.2:3:3,hue=s=0,eq=contrast=1.55:brightness=-0.03:gamma=0.95,vignette=angle=PI/4"
FIN = "unsharp=5:5:0.8:5:5:0.0,noise=alls=2:allf=t"
n_ = [0]
AUD = []
PH = 810; PY = (1920 - PH) // 2
def shot(src, t0, dur, look, xf=0.0, zoom=1.0, lift=1.0, whip=False):
    AUD.append((src, t0, dur))
    iw, ih = size(src)
    top = "/best/" in src   # Twitch clips: his stream shows live captions low in the picture - keep them out of frame
    ch = int(ih * (0.87 if top else 1.0) / zoom) // 2 * 2; cw = min(iw, int(ch * 4 / 3)) // 2 * 2
    x = max(0, min(iw - cw, int(xf * iw))); y = 0 if top else (ih - ch) // 2
    v = f"fps=60,crop={cw}:{ch}:{x}:{y},scale=1080:{PH}:flags=lanczos,setsar=1,"
    if lift != 1.0: v += f"eq=gamma={lift},"
    v += COLOR if look == "color" else BW
    if whip: v += ",boxblur=luma_radius=60:luma_power=2:chroma_radius=30:chroma_power=1,eq=brightness=0.35"
    v += f",{FIN},pad=1080:1920:0:{PY}:black,format=yuv420p"
    n_[0] += 1; out = W / f"s{n_[0]:02d}.mp4"
    run("-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", src, "-vf", v, "-an", "-r", "60", "-c:v", "libx264", "-preset", "medium", "-crf", "12", str(out))
    return out, dur

def red(src, t0, dur, box):   # box = (x, y, side) as fractions of width / height / height
    AUD.append((src, t0, dur))
    iw, ih = size(src); bx, by, bs = int(box[0] * iw), int(box[1] * ih), int(box[2] * ih)
    bw_ = int(bs * 4 / 3); bx = max(0, bx - (bw_ - bs) // 2)
    v = (f"fps=60,crop={bw_}:{bs}:{bx}:{by},scale=1080:{PH}:flags=lanczos,setsar=1,hue=s=0,eq=contrast=2.2:brightness=-0.08,"
         "format=rgb24,colorchannelmixer=rr=1.0:gr=0.25:br=0.3:rg=0:gg=0:bg=0:rb=0:gb=0:bb=0,"
         "drawbox=x=0:y=640:w=260:h=70:color=0xFF4A5A:t=fill:enable='lt(mod(t,0.2),0.1)',"
         "drawbox=x=880:y=140:w=150:h=40:color=0xFF4A5A:t=fill:enable='gte(mod(t,0.2),0.1)',"
         "drawbox=x=60:y=60:w=40:h=110:color=0xFF4A5A:t=fill:enable='lt(mod(t,0.3),0.15)',"
         f"pad=1088:{PH + 8}:4:4,crop=1080:{PH}:'4+4*sin(t*90)':'4+4*cos(t*70)',noise=alls=3:allf=t,pad=1080:1920:0:{PY}:black,format=yuv420p")
    n_[0] += 1; out = W / f"s{n_[0]:02d}.mp4"
    run("-ss", f"{t0:.3f}", "-t", f"{dur:.3f}", "-i", src, "-vf", v, "-an", "-r", "60", "-c:v", "libx264", "-preset", "medium", "-crf", "12", str(out))
    return out, dur

def black(dur):
    AUD.append((None, 0, dur))
    n_[0] += 1; out = W / f"s{n_[0]:02d}.mp4"
    run("-f", "lavfi", "-t", f"{dur:.3f}", "-i", "color=black:s=1080x1920:r=60", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(out))
    return out, dur

def outro(dur, tail=None):
    """VUSI outro, Dec 3 v2: same idea (the word flicking through fonts) but finished: a white flash in, the word
    punching from 112% to 100%, letter-spaced, a soft glow, a red/blue split on every font change, a tiny shake,
    film grain, and a quick fade to black at the very end."""
    AUD.append((tail[0], tail[1], dur) if tail else (None, 0, dur))
    fonts = ["Anton-Regular.ttf", "Cardo-Bold.ttf", "Inter-Bold.otf", "Anton-Regular.ttf", "Inter-SemiBold.otf", "Cardo-Bold.ttf"]
    import random
    rnd = random.Random(7)
    n = max(2, int(round(dur * 60))); swap = 0.18
    (W / "vusi").mkdir(exist_ok=True)
    def word(fi, size, track):
        f = ImageFont.truetype(str(FONTS / fonts[fi % len(fonts)]), size)
        ws = [f.getlength(ch) for ch in "VUSI"]; tw = sum(ws) + track * 3
        bb = f.getbbox("VUSI"); th = bb[3] - bb[1]
        im = Image.new("L", (int(tw) + 40, th + 60), 0); d = ImageDraw.Draw(im); x = 20
        for ch, w_ in zip("VUSI", ws):
            d.text((x, 30 - bb[1]), ch, font=f, fill=255); x += w_ + track
        return im
    for k in range(n):
        t = k / 60; fi = int(t / swap); since = t - fi * swap
        pop = 1 + 0.12 * max(0.0, 1 - t / 0.22) ** 2          # punch in
        size = int(118 * pop)
        m = word(fi, size, int(size * 0.16))
        frame = Image.new("RGB", (1080, 1920), "black")
        glow = m.filter(ImageFilter.GaussianBlur(18)).point(lambda v: int(v * 0.55))
        sx, sy = (rnd.randint(-3, 3), rnd.randint(-3, 3)) if since < 0.05 else (0, 0)   # tiny shake on each change
        cx, cy = (1080 - m.width) // 2 + sx, (1920 - m.height) // 2 + sy
        split = 7 if since < 0.06 else 0                                              # red/blue split on each change
        r = Image.new("L", (1080, 1920), 0); g_ = Image.new("L", (1080, 1920), 0); b_ = Image.new("L", (1080, 1920), 0)
        for ch_img, dx in ((r, -split), (g_, 0), (b_, split)):
            ch_img.paste(glow, (cx + dx, cy), glow); ch_img.paste(m, (cx + dx, cy), m)
        frame = Image.merge("RGB", (r, g_, b_))
        a = 1.0
        if t < 0.07:
            frame = Image.blend(Image.new("RGB", frame.size, "white"), frame, t / 0.07)   # white flash in
        if t > dur - 0.2:
            a = max(0.0, (dur - t) / 0.2)
        if a < 1:
            frame = Image.blend(Image.new("RGB", frame.size, "black"), frame, a)
        frame.save(W / "vusi" / f"o{k:04d}.png")
    n_[0] += 1; out = W / f"s{n_[0]:02d}.mp4"
    run("-framerate", "60", "-i", str(W / "vusi" / "o%04d.png"), "-vf", "noise=alls=5:allf=t,format=yuv420p",
        "-t", f"{dur:.3f}", "-r", "60", "-c:v", "libx264", "-crf", "12", str(out))
    return out, dur


WEB14 = (0.005, 0.16, 0.42)   # webcam on the 1440p (red shirt) streams
WEB10 = (0.01, 0.185, 0.37)   # granny / bowling stream
AEND = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", AUDIO], capture_output=True, text=True).stdout)
# (end time on the timeline, builder) - cut points copied from the reference video
plan = [
    (4.27,  lambda d: shot(c(4), 6.3, d, "color")),                 # motorcycle plowing the beach crowd - "nah I'm just playin'"
    (7.70,  lambda d: shot(c(2), 1.2, d, "color")),                 # "Nick goes psycho": runs the guy over
    (9.80,  lambda d: shot(c(2), 6.0, d, "bw")),                    # blood + his face, going black & white
    (9.95,  lambda d: shot(GRAN, 33.35, d, "bw", whip=True)),        # the drop
    (11.47, lambda d: shot(GRAN, 33.5, d, "bw")),                    # "I'm trying to get her to the edge"
    (13.30, lambda d: shot(GRAN, 43.55, d, "bw")),                   # over she goes: the throw over the rail at ~45.0 (Dec 3: was 41.95, missed it)
    (14.60, lambda d: shot(AIR, 17.4, d, "bw", lift=1.3)),                    # airport stampede
    (15.70, lambda d: shot(c(18), 0.0, d, "bw", lift=1.1)),                   # bodies in the car - "don't tell anyone!"
    (18.03, lambda d: shot(ROB, 10.3, d, "bw")),                              # Nick robs the cash store, shoots at the counter - "give me your money"                            # robbing the store - he shoots at the cashier
    (18.47, lambda d: black(d)),
    (19.47, lambda d: shot(c(9), 22.0, d, "bw")),                             # motorcycle into the car, blood
    (19.90, lambda d: shot(c(2), 8.6, d, "bw", zoom=1.25)),                   # the body
    (20.30, lambda d: red(c(2), 9.0, d, WEB14)),                             # his face, screaming
    (21.20, lambda d: shot(c(14), 9.6, d, "bw", lift=1.45)),                             # over the rail into the pool
    (22.30, lambda d: shot(GRAN, 46.4, d, "bw")),                    # jumps after granny
    (23.60, lambda d: shot(GRAN, 52.9, d, "bw")),                    # WASTED - "we did it"
    (24.20, lambda d: black(d)),
    (AEND,  lambda d: outro(d, tail=(GRAN, 54.2))),
]
parts, t = [], 0.0
for end, make in plan:
    p, d = make(round(end - t, 3)); parts.append(p); t = end
(W / "list.txt").write_text("".join(f"file '{p}'\n" for p in parts))
run("-f", "concat", "-safe", "0", "-i", str(W / "list.txt"), "-c", "copy", str(W / "video.mp4"))

# captions: what he actually says in each shot, a few words at a time, exactly when he says it
WD = {**json.load(open("/tmp/claude-0/words.json")), **json.load(open("/tmp/claude-0/bwords.json"))}
WKEY = {GRAN: "v__ed__ScrumptiousSplendidChickenBudBlast-lpIFNJZqzLXTVkCJ_ab72203e.mp4"}
def sub_png(text, name, size=50, max_w=900):
    f = ImageFont.truetype(ROBOTO, size); f.set_variation_by_name("Condensed Regular"); sp = 9
    width = lambda s_: sum(f.getlength(ch) + sp for ch in s_) - sp
    lines, cur = [], ""
    for wd in text.upper().split():
        tt = (cur + " " + wd).strip()
        if cur and width(tt) > max_w: lines.append(cur); cur = wd
        else: cur = tt
    lines.append(cur)
    lh = int(size * 1.3); w = int(max(width(l) for l in lines)) + 60; h = lh * len(lines) + 40
    def draw(dd, fill):
        for i, l in enumerate(lines):
            x = (w - width(l)) / 2
            for ch in l:
                dd.text((x, 14 + i * lh), ch, font=f, fill=fill); x += f.getlength(ch) + sp
    im = Image.new("RGBA", (w, h)); sh = Image.new("RGBA", (w, h))
    draw(ImageDraw.Draw(sh), (0, 0, 0, 235)); sh = sh.filter(ImageFilter.GaussianBlur(6))
    im.alpha_composite(sh, (0, 2)); draw(ImageDraw.Draw(im), (255, 255, 255, 250))
    p = W / f"{name}.png"; im.save(p); return str(p)
OUTRO_SRC = None
CAP_END = 22.30   # Dec 3: captions stop where the outro starts (the WASTED shot, black, VUSI)
events, t = [], 0.0
OVR = {}
for (src, t0, d) in AUD:
    if (src, t0) in OVR:
        events.append((t + 0.15, t + d, OVR[(src, t0)]))
    elif src:
        ws = [w_ for w_ in WD.get(WKEY.get(src, Path(src).name), []) if t0 - 0.05 <= w_[0] < t0 + d - 0.12]
        chunks, cur = [], []
        for w_ in ws:
            cur.append(w_)
            if len(cur) >= 4 or re.search(r"[.!?,]$", w_[2]): chunks.append(cur); cur = []
        if cur: chunks.append(cur)
        for i, ch in enumerate(chunks):
            a = t + max(0.0, ch[0][0] - t0 - 0.03)
            nxt = t + (chunks[i + 1][0][0] - t0 - 0.03 if i + 1 < len(chunks) else d)
            b = min(nxt, t + ch[-1][1] - t0 + 0.8, t + d)
            txt = " ".join(x[2] for x in ch).strip(" ,").replace("bitch", "b*tch").replace("killed them", "killed him")
            txt = re.sub(r"\s+I$", "", txt)   # no dangling last word ("edge I")
            if src != OUTRO_SRC and b - a > 0.15 and a < CAP_END - 0.2: events.append((a, min(b, CAP_END), txt))
    t += d
ins, flt, last = ["-i", str(W / "video.mp4"), "-i", str(W / "audio.wav")], "", "0:v"
for i, (a, b, txt) in enumerate(events):
    ins += ["-i", sub_png(txt, f"cap{i}")]
    flt += f"{';' if flt else ''}[{last}][{i + 2}:v]overlay=(W-w)/2:960-h/2:enable='between(t,{a:.2f},{b:.2f})'[c{i}]"; last = f"c{i}"
    print(f"{a:5.2f}-{b:5.2f} {txt}")
# sound: your clip's music (its baked-in voice lines taken out) + each shot's own sound, so his mouth matches his words
parts, prev = [], None
for i, (src, t0, d) in enumerate(AUD):
    if src is None and prev:   # black flash / ending: his sound carries on from the shot before
        src, t0 = prev[0], prev[1] + prev[2]
    prev = (src, t0, d)
    p = W / f"a{i:02d}.wav"
    if src is None:
        run("-f", "lavfi", "-t", f"{d:.4f}", "-i", "anullsrc=r=48000:cl=stereo", "-c:a", "pcm_s16le", str(p))
    else:
        run("-ss", f"{t0:.4f}", "-t", f"{d:.4f}", "-i", src, "-vn", "-af",
            f"aresample=48000,aformat=channel_layouts=stereo,apad,atrim=0:{d:.4f},afade=t=in:d=0.04,afade=t=out:st={max(0, d - 0.04):.4f}:d=0.04",
            "-c:a", "pcm_s16le", str(p))
    parts.append(p)
(W / "alist.txt").write_text("".join(f"file '{p}'\n" for p in parts))
run("-f", "concat", "-safe", "0", "-i", str(W / "alist.txt"), "-c", "copy", str(W / "voice.wav"))
NICK = [(0.0, 5.3), (10.7, 12.1), (12.7, 15.0), (15.4, 16.1), (17.8, 21.5)]   # his old lines inside the song
inw = "+".join(f"between(t,{a},{b})" for a, b in NICK)
g = f"if({inw},1,0)"
run("-i", AUDIO, "-i", "/tmp/claude-0/sep/music.wav", "-i", str(W / "voice.wav"), "-filter_complex",
    # song as is, except where his old lines are: there the clean music (gentle 0.25 s blends, so nothing drops out)
    f"[0:a]aresample=48000,volume='1-0.85*({g})':eval=frame,asetpts=N/SR/TB[s];"
    f"[1:a]aresample=48000,volume='1.6*({g})':eval=frame[m];"
    "[s][m]amix=inputs=2:normalize=0,alimiter=limit=0.9,loudnorm=I=-14:TP=-2:LRA=7,aresample=48000,asetpts=N/SR/TB[bed];"
    "[2:a]aresample=48000,highpass=f=90,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,dynaudnorm=f=150:g=7:p=0.9,volume=0.45,asetpts=N/SR/TB[v];"
    # Dec 3 fix: 'duration=first' after loudnorm ended the sound at 22.7 s (3 s early) - keep the longest, trim to the song
    "[bed][v]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95,loudnorm=I=-13:TP=-1.0:LRA=8,aresample=48000,asetpts=N/SR/TB,"
    f"atrim=0:{AEND:.3f},afade=t=out:st={AEND - 0.35:.3f}:d=0.35[a]",
    "-map", "[a]", "-t", f"{AEND:.3f}", "-c:a", "pcm_s16le", str(W / "audio.wav"))
out = Path("/tmp/claude-0/v10/NickEh30_best_of_VUSI_edit_v7.mp4")
run(*ins, "-filter_complex", flt + f";[{last}]format=yuv420p[v]", "-map", "[v]", "-map", "1:a", "-c:v", "libx264", "-preset", "slow",
    "-crf", "15", "-profile:v", "high", "-r", "60", "-c:a", "aac", "-b:a", "256k", "-t", f"{AEND:.3f}", "-movflags", "+faststart", str(out))
print("done", out)
