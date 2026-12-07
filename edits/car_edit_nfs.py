"""M340i edit in the movie-edit style: spoken BMW quote intro, then 'addiction - Slowed'.
Slow stabilized pans, cuts on the beat (0.515 s), lights wake on the first music lift, 60 fps.
Run: python3 car_edit_nfs.py <raw_dir> <quote.wav> <music.wav> <out.mp4>
"""
import subprocess, sys, os

RAW, QUOTE, MUSIC, OUT = sys.argv[1:5]
Q0, Q1 = 0.12, 4.37      # quote span in the quote recording
# v3: quote alone with cinematic captions, a short pause, then the song comes in on its lift
# exactly as the tail lights wake up.
GAP = 0.35                       # pause after the quote
DROP_T = (Q1 - Q0) + GAP         # song enters here
LIFT = 19.43                     # song lift in the music recording
OFF = LIFT - DROP_T              # music-recording time at t=0 (only used after DROP_T)
beat = lambda k: 5.525 + 0.515 * k - OFF
CUTS = [0, 2.0, 3.4, beat(27), beat(31), beat(35), beat(39), beat(43), beat(48), beat(52), beat(59)]
LIGHTS_AT = beat(27)
CAPTIONS = [("The BMW engineers", 0.15, 1.85), ("knew exactly what they were doing.", 1.95, 4.15)]
SHOTS = [("IMG_5398", 0.2), ("IMG_5404", 1.0),
         ("IMG_5396", 6.97 - (LIGHTS_AT - 3.4)), ("IMG_5396", 6.97),
         ("IMG_5402", 0.0), ("IMG_5404", 3.5), ("IMG_5403", 0.5), ("IMG_5401", 6.4),
         ("IMG_5402", 3.8), ("IMG_5396", 10.5)]
GRADE = ("eq=gamma=1.08:contrast=1.04:saturation=1.18,"
         "colorbalance=rs=-0.03:bs=0.06:bm=0.03:rh=0.03:gh=0.01,"
         "curves=all='0/0.02 0.15/0.12 0.5/0.5 0.85/0.82 1/0.93',vignette=PI/7,noise=alls=2:allf=t")
FPS = 30
os.makedirs("seg", exist_ok=True)
parts = []
for i, (clip, st) in enumerate(SHOTS):
    dur = CUTS[i + 1] - CUTS[i]
    n = round(CUTS[i + 1] * FPS) - round(CUTS[i] * FPS)
    trf = f"seg/{i:02d}.trf"
    src = ["-ss", f"{st:.3f}", "-t", f"{dur+0.3:.3f}", "-i", f"{RAW}/{clip}.mov"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", *src, "-vf",
                    f"scale=1080:1920,vidstabdetect=shakiness=6:accuracy=12:result={trf}", "-f", "null", "-"], check=True)
    z = f"(1+0.03*n/{max(n-1,1)})"
    vf = (f"scale=1080:1920:flags=lanczos,vidstabtransform=input={trf}:smoothing=40:optzoom=1:interpol=bicubic,"
          f"fps={FPS},scale=w='trunc(1080*{z}/2)*2':h='trunc(1920*{z}/2)*2':eval=frame,crop=1080:1920,{GRADE}")
    if i == 0:
        vf += ",fade=t=in:st=0:d=0.6"
    if i == len(SHOTS) - 1:
        vf += f",fade=t=out:st={dur-1.2:.3f}:d=1.2"
    out = f"seg/{i:02d}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *src, "-vf", vf, "-an", "-frames:v", str(n),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", out], check=True)
    parts.append(out)
with open("seg/list.txt", "w") as f:
    f.writelines(f"file '{os.path.basename(p)}'\n" for p in parts)

CAPS = ",".join(
    "drawtext=fontfile=FONT:text='%s':fontsize=46:fontcolor=white:"
    "alpha='if(lt(t,%.2f),0,if(lt(t,%.2f),(t-%.2f)/0.25,if(lt(t,%.2f),1,max(0,1-(t-%.2f)/0.25))))':"
    "x=(w-tw)/2:y=h*0.80:shadowcolor=black@0.7:shadowx=0:shadowy=2"
    % (txt.replace("'", "\u2019"), a0, a0 + 0.25, a0, a1, a1) for txt, a0, a1 in CAPTIONS).replace(
    "FONT", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "Inter-SemiBold.otf"))
total = CUTS[-1]
qd = Q1 - Q0
af = (f"[0:a]atrim={Q0}:{Q1},asetpts=N/SR/TB,afade=t=in:d=0.05,afade=t=out:st={qd-0.3:.3f}:d=0.3,"
      f"loudnorm=I=-15:TP=-1.5,apad=pad_dur={GAP:.3f}[q];"
      f"[1:a]atrim={LIFT-0.03:.3f}:{OFF + total + 0.1:.3f},asetpts=N/SR/TB,afade=t=in:d=0.03,"
      f"afade=t=out:st={total-DROP_T-1.4:.3f}:d=1.4,loudnorm=I=-14:TP=-1.5[m];"
      f"[q][m]concat=n=2:v=0:a=1,atrim=0:{total:.3f}[a]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", QUOTE, "-i", MUSIC, "-filter_complex", af,
                "-map", "[a]", "-ar", "48000", "seg/audio.wav"], check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "seg/list.txt", "-i", "seg/audio.wav",
                "-map", "0:v", "-map", "1:a", "-vf",
                "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=fdiff:scd_threshold=8," + CAPS,
                "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "24M", "-bufsize", "48M",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", OUT], check=True)
print("done", OUT, "cuts", [round(c, 2) for c in CUTS])
