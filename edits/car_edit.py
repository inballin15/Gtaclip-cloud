"""Car page comeback edit v2 (M340i night shoot) cut to the chosen TikTok sound.
Inputs (release Car-footage): IMG_5396..5404.mov + the sound video. Sound: ~102 BPM,
beat grid 0.08 + 0.5888*k, 808 drop at 5.38 s (tail lights wake up on it).
Run: python3 car_edit.py <raw_dir> <sound.wav> <font.ttf> <out.mp4>
"""
import subprocess, sys, os

RAW, SND, FONT, OUT = sys.argv[1:5]
GRADE = ("eq=gamma=1.08:contrast=1.04:saturation=1.18,"
         "colorbalance=rs=-0.03:bs=0.06:bm=0.03:rh=0.03:gh=0.01,"
         "curves=all='0/0.02 0.15/0.12 0.5/0.5 0.85/0.82 1/0.93',"
         "vignette=PI/7,noise=alls=2:allf=t")
# v3 = clean cinematic: real speed only, hard cuts on the beat, slow subtle push-ins, no text/flash/shake.
CLEAN = True
INTRO = "it's been a while."
# clip, src_start, out_dur, speed, zoom_from, zoom_to, punch, shake, flash, text
SHOTS = [
    ("IMG_5398", 0.2, 1.846, 1, 1.10, 1.22, 0, 0, 0, INTRO),
    ("IMG_5404", 2.0, 1.767, 1, 1.08, 1.14, 0, 0, 0, INTRO),
    ("IMG_5396", 5.204, 1.766, 1, 1.06, 1.20, 0, 0, 0, None),
    ("IMG_5396", 6.97, 1.178, 1, 1.22, 1.08, 1, 1, 1, None),   # DROP: lights wake up
    ("IMG_5404", 0.0, 0.500, 1, 1.08, 1.10, 1, 0, 0, None),     # ramp in
    ("IMG_5404", 0.5, 0.678, 2.8, 1.10, 1.14, 0, 0, 0, None),
    ("IMG_5402", 3.0, 0.450, 1, 1.08, 1.10, 1, 0, 0, None),
    ("IMG_5402", 3.45, 0.728, 2.5, 1.10, 1.16, 0, 0, 0, None),
    ("IMG_5403", 1.0, 0.589, 1.5, 1.08, 1.14, 1, 0, 0, None),
    ("IMG_5404", 6.0, 0.589, 2, 1.14, 1.08, 1, 0, 0, None),
    ("IMG_5401", 5.5, 0.600, 3.5, 1.06, 1.08, 1, 0, 0, None),  # roll-in
    ("IMG_5401", 7.6, 0.577, 3.2, 1.08, 1.12, 0, 1, 0, None),
    ("IMG_5402", 6.0, 1.178, 1, 1.18, 1.08, 1, 1, 0, None),
    ("IMG_5396", 9.0, 2.135, 1, 1.06, 1.20, 1, 0, 0, "back."),
]
SYNC = True  # v5: cuts land on the 808 hits (3-3-2 pattern), slow stabilized pans
PANS = True  # v4: few long slow pans, car is the focus, stabilized
CUTS = [0, 1.846, 4.200, 5.379, 7.146, 8.912, 10.090, 11.856, 13.034, 14.58]
SYNC_SHOTS = [("IMG_5404", 1.0), ("IMG_5402", 0.0), ("IMG_5396", 5.79), ("IMG_5396", 6.97),
              ("IMG_5404", 3.5), ("IMG_5402", 3.8), ("IMG_5403", 0.5), ("IMG_5404", 6.5), ("IMG_5396", 10.5)]
if SYNC:
    SHOTS = [(c, st, CUTS[i+1]-CUTS[i], 1, 1.00, 1.03, 0, 0, 0, None) for i, (c, st) in enumerate(SYNC_SHOTS)]
elif PANS:
    SHOTS = [
        ("IMG_5404", 1.0, 3.613, 1, 1.00, 1.02, 0, 0, 0, None),   # side pan wheel -> rear
        ("IMG_5396", 5.204, 1.766, 1, 1.00, 1.03, 0, 0, 0, None),  # dark rear, build
        ("IMG_5396", 6.97, 3.533, 1, 1.03, 1.06, 0, 0, 0, None),   # drop: lights wake up
        ("IMG_5402", 3.0, 2.355, 1, 1.00, 1.02, 0, 0, 0, None),    # front pan into grille
        ("IMG_5403", 0.5, 3.313, 1, 1.00, 1.03, 0, 0, 0, None),    # front 3/4 pan, fade out
    ]
elif CLEAN:
    SHOTS = [
        ("IMG_5404", 2.0, 1.846, 1, 1.00, 1.04, 0, 0, 0, None),
        ("IMG_5402", 0.0, 1.767, 1, 1.00, 1.04, 0, 0, 0, None),
        ("IMG_5396", 5.204, 1.766, 1, 1.00, 1.05, 0, 0, 0, None),
        ("IMG_5396", 6.97, 2.355, 1, 1.05, 1.08, 0, 0, 0, None),  # drop: lights wake up
        ("IMG_5404", 0.0, 1.178, 1, 1.00, 1.03, 0, 0, 0, None),
        ("IMG_5402", 6.0, 1.178, 1, 1.00, 1.03, 0, 0, 0, None),
        ("IMG_5403", 1.5, 1.177, 1, 1.03, 1.00, 0, 0, 0, None),
        ("IMG_5401", 8.3, 1.178, 1, 1.00, 1.03, 0, 0, 0, None),
        ("IMG_5396", 11.0, 2.135, 1, 1.00, 1.05, 0, 0, 0, None),
    ]
FPS = 30
os.makedirs("seg", exist_ok=True)
parts = []
for i, (clip, st, dur, sp, z0, z1, punch, shake, flash, txt) in enumerate(SHOTS):
    n = round(sum(x[2] for x in SHOTS[:i+1]) * FPS) - round(sum(x[2] for x in SHOTS[:i]) * FPS)
    z = f"({z0}+({z1}-{z0})*n/{max(n-1,1)})"
    if punch:
        z += "*(1+0.09*exp(-n/3))"
    blur = f",tmix=frames={round(sp)}" if sp >= 1.4 else ""
    sx = "+14*sin(n*2.1)*exp(-n/9)" if shake else ""
    sy = "+10*cos(n*1.7)*exp(-n/9)" if shake else ""
    stab = ""
    if PANS:
        trf = f"seg/{i:02d}.trf"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(st), "-t", f"{dur*sp+0.2:.3f}",
                        "-i", f"{RAW}/{clip}.mov", "-vf",
                        f"scale=1080:1920,vidstabdetect=shakiness=6:accuracy=12:result={trf}",
                        "-f", "null", "-"], check=True)
        stab = f",vidstabtransform=input={trf}:smoothing=40:optzoom=1:interpol=bicubic"
    vf = (f"setpts=(PTS-STARTPTS)/{sp},scale=1080:1920:flags=lanczos{stab}{blur},fps={FPS},"
          f"scale=w='trunc(1080*{z}/2)*2':h='trunc(1920*{z}/2)*2':eval=frame,"
          f"crop=1080:1920:x='(iw-1080)/2{sx}':y='(ih-1920)/2{sy}',{GRADE}")
    if txt:
        t0 = 0.9 if txt == "back." else 0
        vf += (f",drawtext=fontfile={FONT}:text='{txt.replace(chr(39), chr(8217))}':fontsize=66:"
               f"fontcolor=white@0.93:x=(w-tw)/2:y=h*0.70:shadowcolor=black@0.6:shadowx=2:shadowy=2"
               f":enable='gte(t,{t0})'")
    if i == 0:
        vf += ",fade=t=in:st=0:d=0.4"
    if flash:
        vf += ",fade=t=in:st=0:d=0.15:color=white"
    if i == len(SHOTS) - 1:
        vf += f",fade=t=out:st={dur-0.6:.3f}:d=0.6"
    out = f"seg/{i:02d}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(st), "-t", f"{dur*sp+0.2:.3f}",
                    "-i", f"{RAW}/{clip}.mov", "-vf", vf, "-an", "-frames:v", str(n),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", out],
                   check=True)
    parts.append(out)

with open("seg/list.txt", "w") as f:
    f.writelines(f"file '{os.path.basename(p)}'\n" for p in parts)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "seg/list.txt",
                "-i", SND, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium",
                "-crf", "19", "-maxrate", "18M", "-bufsize", "36M", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", OUT], check=True)
print("done", OUT)
