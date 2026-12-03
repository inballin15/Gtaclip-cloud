"""Car page comeback edit (M340i night shoot).
Inputs: release Car-footage (IMG_5396..5404.mov) in ./raw. Output: car_edit.mp4 (1080x1920).
Cut on a 140 BPM grid; the drop (tail lights waking up) lands at 3.43 s.
Run: python3 car_edit.py <raw_dir> <font.ttf> <out.mp4>
"""
import subprocess, sys, os

RAW, FONT, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
B = 60 / 140  # one beat
GRADE = ("eq=contrast=1.18:brightness=-0.03:saturation=1.3,"
         "curves=r='0/0 0.25/0.18 1/0.95':g='0/0 0.25/0.2 1/0.97':b='0/0.03 0.25/0.26 1/1',"
         "vignette=PI/4.5,noise=alls=7:allf=t")

# (clip, start, beats, speed, zoom_from, zoom_to, keep_audio, text)
SHOTS = [
    ("IMG_5398", 0.5, 2, 1.0, 1.25, 1.32, True, "it's been a while."),
    ("IMG_5396", 4.43, 6, 1.0, 1.0, 1.12, True, "it's been a while."),
    ("IMG_5396", 6.97, 4, 1.0, 1.18, 1.0, True, None),        # drop: lights wake up
    ("IMG_5404", 0.0, 2, 2.0, 1.05, 1.15, False, None),
    ("IMG_5404", 3.0, 2, 2.0, 1.15, 1.05, False, None),
    ("IMG_5404", 6.0, 2, 2.0, 1.05, 1.15, False, None),
    ("IMG_5402", 3.0, 2, 2.0, 1.0, 1.1, False, None),
    ("IMG_5402", 6.0, 2, 2.0, 1.1, 1.2, False, None),
    ("IMG_5403", 1.0, 2, 2.0, 1.15, 1.05, False, None),
    ("IMG_5401", 6.1, 4, 2.0, 1.0, 1.08, False, None),       # roll-in
    ("IMG_5396", 10.0, 4, 1.0, 1.12, 1.0, True, None),       # outro hold
    ("IMG_5396", 13.0, 2, 1.0, 1.0, 1.0, True, "back."),
]

os.makedirs("seg", exist_ok=True)
parts = []
for i, (clip, st, beats, sp, z0, z1, aud, txt) in enumerate(SHOTS):
    dur = beats * B
    src_len = dur * sp
    n = round(dur * 30)
    z = f"{z0}+({z1}-{z0})*n/{max(n-1,1)}"
    vf = (f"setpts=(PTS-STARTPTS)/{sp},scale=1080:1920,fps=30,"
          f"scale=w='1080*({z})':h='1920*({z})':eval=frame,crop=1080:1920,{GRADE}")
    if txt:
        vf += (f",drawtext=fontfile={FONT}:text='{txt.replace(chr(39), chr(8217))}':fontsize=64:"
               f"fontcolor=white@0.92:x=(w-tw)/2:y=h*0.72:shadowcolor=black@0.6:shadowx=2:shadowy=2")
    if i == 2:   # white flash on the drop
        vf += ",fade=t=in:st=0:d=0.12:color=white"
    if i == len(SHOTS) - 1:
        vf += f",fade=t=out:st={dur-0.5:.3f}:d=0.5"
    af = (f"atempo={sp}," if sp != 1 else "") + ("volume=1.0" if aud else "volume=0.25")
    af += f",apad,atrim=0:{dur:.4f}"
    out = f"seg/{i:02d}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(st), "-t", f"{src_len+0.1:.3f}",
                    "-i", f"{RAW}/{clip}.mov", "-vf", vf, "-af", af, "-frames:v", str(n),
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2", "-t", f"{dur:.4f}", out], check=True)
    parts.append(out)

with open("seg/list.txt", "w") as f:
    f.writelines(f"file '{os.path.basename(p)}'\n" for p in parts)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "seg/list.txt",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
                "-movflags", "+faststart", "-c:a", "aac", "-b:a", "192k", OUT], check=True)
print("done", OUT)
