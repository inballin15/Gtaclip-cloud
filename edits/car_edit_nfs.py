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
# v5: reference (Thor edit) style: bold white caps, 1-2 words at a time, dead centre, synced to the words
# word onsets measured from the quote's voice energy (quote time minus Q0), switching ~40 ms early
CAPTIONS = [("THE BMW", 0.05, 1.07), ("ENGINEERS", 1.07, 1.82), ("KNEW EXACTLY", 1.82, 2.69),
            ("WHAT THEIR", 2.69, 3.14), ("OBJECTIVE WAS", 3.14, 4.45)]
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

# v4 captions: thin, widely spaced Montserrat Light caps with a soft glow, rendered as PNGs
from PIL import Image, ImageDraw, ImageFont, ImageFilter
MONT = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"
def caption_png(text, path, size=68):
    font = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "fonts", "Inter-Bold.otf"), size)
    W, H = 1080, 1920
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).text((W / 2, H / 2 + 3), text, font=font, fill=(0, 0, 0, 190), anchor="mm",
                                stroke_width=3, stroke_fill=(0, 0, 0, 190))
    shadow = shadow.filter(ImageFilter.GaussianBlur(4))
    d.text((W / 2, H / 2), text, font=font, fill=(255, 255, 255, 255), anchor="mm",
           stroke_width=2, stroke_fill=(20, 20, 20, 200))
    Image.alpha_composite(shadow, layer).save(path)
for j, (txt, a0, a1) in enumerate(CAPTIONS):
    caption_png(txt, f"seg/cap{j}.png")
total = CUTS[-1]
qd = Q1 - Q0
PRE = 1.6   # song fades in under the end of the quote, then hits full on its lift (no hard switch)
af = (f"[0:a]atrim={Q0}:{Q1},asetpts=N/SR/TB,afade=t=in:d=0.05,loudnorm=I=-15:TP=-1.5,"
      f"afade=t=out:st=4.12:d=0.4,apad=whole_dur={total:.3f}[q];"
      f"[1:a]atrim={LIFT-PRE:.3f}:{OFF + total + 0.1:.3f},asetpts=N/SR/TB,loudnorm=I=-14:TP=-1.5,"
      f"volume='if(lt(t,{PRE-0.03:.3f}),0.32*t/{PRE:.3f},1)':eval=frame,"
      f"afade=t=out:st={total-(DROP_T-PRE)-1.4:.3f}:d=1.4,adelay={int((DROP_T-PRE)*1000)}:all=1[m];"
      f"[q][m]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95,atrim=0:{total:.3f}[a]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", QUOTE, "-i", MUSIC, "-filter_complex", af,
                "-map", "[a]", "-ar", "48000", "seg/audio.wav"], check=True)
VF = "[0:v]minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=fdiff:scd_threshold=8[v0];"
for j, (txt, a0, a1) in enumerate(CAPTIONS):
    VF += (f"[{j+2}:v]format=rgba,fade=t=in:st={a0}:d=0.03:alpha=1,fade=t=out:st={a1-0.03:.2f}:d=0.03:alpha=1[c{j}];"
           f"[v{j}][c{j}]overlay=0:0:shortest=1[v{j+1}];")
VF = VF.rstrip(";").rsplit("[", 1)[0] + "[v]"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "seg/list.txt", "-i", "seg/audio.wav",
                *sum([["-loop", "1", "-t", f"{total:.3f}", "-framerate", "60", "-i", f"seg/cap{j}.png"] for j in range(len(CAPTIONS))], []),
                "-filter_complex", VF, "-map", "[v]", "-map", "1:a",
                "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "24M", "-bufsize", "48M",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", OUT], check=True)
print("done", OUT, "cuts", [round(c, 2) for c in CUTS])
