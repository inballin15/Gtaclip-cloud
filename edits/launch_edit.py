"""RECIPE (Dec 4 2026) - "GTA 6 launch day" cinematic edit: Trailer 1 (its own song: Love Is a Long Road) cut with
streamers' first reactions (Nov 18-19), ending on the VI logo. 1080x1920, cinematic 16:9 band on black, film grain.
Inputs (see launch_setup in the docstring below): /tmp/tr/trailer.mp4 (Nicholas's upload) + /tmp/tr/c/<login>_clip_NN.mp4
(Actions "best clips" with window 2026-11-18:2026-11-20; files on the raw-footage release).
Safety: gameplay behind Kai / ohnePixel / Clix had nudity -> those are FACE-ONLY shots. Never show that gameplay.
Rebuild: python3 edits/launch_edit.py  -> /tmp/tr/GTA6_launch_day_edit.mp4
"""
import json
import subprocess
from pathlib import Path

T = Path("/tmp/tr"); C = T / "c"; W = T / "w"; W.mkdir(exist_ok=True)
FONT = str(Path(__file__).resolve().parent.parent / "fonts" / "Inter-Bold.otf")
FPS, BW, BH = 30, 1080, 608          # the cinematic band
BY = (1920 - BH) // 2
TR = T / "trailer.mp4"

# webcam boxes (found with pipeline.find_cam_info, checked by eye)
CAM = {"kaicenat_clip_00": (0.0023, 0.4056, 0.1977, 0.3123), "ohnepixel_clip_03": (0.0750, 0.7139, 0.1180, 0.1864),
       "ishowspeed_clip_01": (0.0280, 0.4141, 0.1487, 0.2351), "clix_clip_00": (0.0508, 0.0880, 0.1531, 0.2420)}

# (kind, source, start, dur, label)  kind: T = trailer, S = streamer full frame, F = streamer face only
A = [("T", None, 3.0, 3.9, ""), ("S", "lacy_clip_00", 3.3, 2.7, "LACY"), ("T", None, 11.0, 2.0, ""),
     ("S", "jynxzi_clip_03", 4.9, 2.7, "JYNXZI"), ("T", None, 13.2, 2.0, ""), ("F", "kaicenat_clip_00", 1.7, 1.6, "KAI CENAT"),
     ("T", None, 17.9, 2.6, "")]
B = [("T", None, 69.9, 2.5, ""), ("F", "ohnepixel_clip_03", 2.5, 1.0, "OHNEPIXEL"), ("T", None, 61.0, 2.4, ""),
     ("F", "ishowspeed_clip_01", 0.0, 1.8, "ISHOWSPEED"), ("T", None, 66.0, 1.4, ""), ("F", "clix_clip_00", 3.0, 2.1, "CLIX"),
     ("T", None, 77.0, 1.6, ""), ("T", None, 79.0, 5.3, "")]
SONG = [(3.0, sum(s[3] for s in A)), (69.9, sum(s[3] for s in B))]


def run(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)


def src(name):
    return str(next(C.glob(name + "*.mp4")))


def shot(i, kind, name, ss, d, label, first=False):
    out = W / f"v{i:02d}.mp4"
    n = int(round(d * FPS))
    if kind == "T":   # trailer: upscale, slow push-in 1.00 -> 1.05
        z = f"(1+0.05*n/{n})"
        f = (f"[0:v]fps={FPS},scale={BW}:{BH}:flags=lanczos,unsharp=5:5:0.6,"
             f"scale=w='trunc({BW}*{z}/2)*2':h='trunc({BH}*{z}/2)*2':eval=frame,crop={BW}:{BH},setsar=1[b]")
        inp = ["-ss", f"{ss}", "-t", f"{d}", "-i", str(TR)]
    else:
        inp = ["-ss", f"{ss}", "-t", f"{d}", "-i", src(name)]
        z = f"(1+0.10*pow(max(0,1-n/{min(n, 9)}),2))"   # quick punch-in that settles
        if kind == "S":   # full stream frame (safe gameplay only)
            f = (f"[0:v]fps={FPS},scale={BW}:{BH}:flags=lanczos,"
                 f"scale=w='trunc({BW}*{z}/2)*2':h='trunc({BH}*{z}/2)*2':eval=frame,crop={BW}:{BH},setsar=1[b]")
        else:             # face only: the webcam as big as fits, on a blurred copy of itself
            x, y, w, h = CAM[name]
            cr = f"crop=iw*{w}:ih*{h}:iw*{x}:ih*{y}"
            f = (f"[0:v]fps={FPS},{cr},split[c1][c2];[c1]scale={BW}:{BH},boxblur=24:2,eq=brightness=-0.12[bg];"
                 f"[c2]scale=-2:{BH}:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:0,"
                 f"scale=w='trunc({BW}*{z}/2)*2':h='trunc({BH}*{z}/2)*2':eval=frame,crop={BW}:{BH},setsar=1[b]")
    f += (f";[b]eq=contrast=1.06:saturation=1.08,vignette=PI/5,noise=alls=6:allf=t[b2];"
          f"color=black:s=1080x1920:r={FPS}:d={d}[bk];[bk][b2]overlay=0:{BY}:shortest=1")
    if label:   # small spaced name tag under the band
        f += (f",drawtext=fontfile={FONT}:text='{label}':fontsize=34:fontcolor=white@0.92:x=60:y={BY + BH + 26}"
              f":alpha='min(1,t/0.15)'")
        f += f",drawbox=x=60:y={BY + BH + 72}:w=56:h=4:color=0xff2e88@0.95:t=fill"
    if first:   # opening line above the band
        f += (f",drawtext=fontfile={FONT}:text='november 18, 2026':fontsize=40:fontcolor=white:x=(w-text_w)/2:y={BY - 96}"
              f":alpha='if(lt(t,0.4),t/0.4,if(gt(t,{d - 0.4}),({d}-t)/0.4,1))'")
    f += ",format=yuv420p[v]"
    run(*inp, "-filter_complex", f, "-map", "[v]", "-frames:v", str(n), "-r", str(FPS),
        "-c:v", "libx264", "-preset", "medium", "-crf", "14", str(out))
    return out, n / FPS


def main():
    shots, t, ev = [], 0.0, []
    for i, s in enumerate(A + B):
        p, d = shot(i, *s, first=(i == 0))
        shots.append(p)
        if s[0] != "T":
            ev.append((t, s[1], s[2], d))
        t += d
    total = t
    # flashes: the jump to part 2 and the logo
    flash_at = [sum(s[3] for s in A), total - B[-1][3]]
    lst = W / "list.txt"; lst.write_text("".join(f"file '{p}'\n" for p in shots))
    run("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(W / "cat.mp4"))
    fl = ",".join(f"eq=brightness='if(between(t,{a:.3f},{a + 0.1:.3f}),0.6*(1-(t-{a:.3f})/0.1),0)':eval=frame" for a in flash_at)
    run("-i", str(W / "cat.mp4"), "-vf", fl + ",format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "16",
        "-r", str(FPS), str(W / "video.mp4"))
    # sound: the trailer song (two parts, joined on a beat), dipped under each streamer, their voice on top
    ins = ["-ss", str(SONG[0][0]), "-t", str(SONG[0][1] + 0.1), "-i", str(TR),
           "-ss", str(SONG[1][0]), "-t", str(SONG[1][1]), "-i", str(TR)]
    flt = "[0:a]aresample=48000[a0];[1:a]aresample=48000[a1];[a0][a1]acrossfade=d=0.1:c1=tri:c2=tri[song];"
    duck = "+".join(f"between(t,{a - 0.05:.2f},{a + d + 0.05:.2f})" for a, _, _, d in ev)
    flt += f"[song]volume='if({duck},0.28,1)':eval=frame[sd];"
    mix = ["[sd]"]
    for k, (a, name, ss, d) in enumerate(ev):
        ins += ["-ss", str(ss), "-t", str(d), "-i", src(name)]
        ms = int(a * 1000)
        flt += (f"[{k + 2}:a]aresample=48000,highpass=f=80,dynaudnorm=f=120:g=5,volume=1.15,"
                f"afade=t=in:d=0.03,afade=t=out:st={d - 0.06:.2f}:d=0.06,adelay={ms}|{ms}[v{k}];")
        mix.append(f"[v{k}]")
    flt += (f"{''.join(mix)}amix=inputs={len(mix)}:duration=first:normalize=0,alimiter=limit=0.95,"
            f"aresample=48000,asetpts=N/SR/TB,atrim=0:{total:.3f},afade=t=out:st={total - 0.6:.3f}:d=0.6[a]")
    run(*ins, "-filter_complex", flt, "-map", "[a]", "-t", f"{total:.3f}", str(W / "audio.wav"))
    out = T / "GTA6_launch_day_edit.mp4"
    run("-i", str(W / "video.mp4"), "-i", str(W / "audio.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow",
        "-b:v", "18M", "-maxrate", "22M", "-bufsize", "36M", "-pix_fmt", "yuv420p",   # under 100 MB (GitHub)
        "-c:a", "aac", "-b:a", "256k", "-t", f"{total:.3f}", "-movflags", "+faststart", str(out))
    print("done", out, round(total, 2), "s")


if __name__ == "__main__":
    main()
