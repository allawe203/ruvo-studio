"""Merge episode 01 (3D): frames from every machine -> 1080p, text overlays, end card, the episode sound.
usage: python3 ep01_merge.py OUT.mp4 FRAMEDIR [FRAMEDIR ...]   (needs skia + ffmpeg: run on the cloud machine)
Overlays and timings are the same as the 2D episode (src/ep01.py), drawn on top of the 3D frames."""
import os, sys, json, math, subprocess, glob
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "src")
sys.path.insert(0, SRC)
import numpy as np, skia
from PIL import Image
import fx
from ep_engine import counter, badge, chapter
from rig import fill_paint
W, H, FPS = 1920, 1080, 24
D = json.load(open(os.path.join(HERE, "ep01_shots.json")))
SH = D["shots"]; NF = int(math.ceil(D["dur"] * FPS))
MIX = os.path.join(HERE, "..", "work", "ep01", "ep01_mix.wav")

def S(k, off=0.0):
    return D["lines"][k]["start"] + off

def shot_of(tg):
    for s in SH:
        if s["start"] <= tg < s["start"] + s["dur"]:
            return s
    return SH[-1]

# overlays per shot: fn(c, t, d)
OV = {
    "c_01": lambda c, t, d: counter(c, 4000, t - 0.4),
    "c_05": lambda c, t, d: badge(c, "IF YOU STOP...", t - 0.2, y=980, size=80, fill=0xFFFFFF),
    "c_06": lambda c, t, d: counter(c, 1, t - 0.6),
    "p_01": lambda c, t, d: badge(c, "40 YEARS · NEVER LATE", t - 0.3, y=960, size=84),
    "w_05": lambda c, t, d: badge(c, "REAL FACT", t - 0.3, x=1680, y=110, size=56, fill=0xFFC93C),
    "w_15": lambda c, t, d: (fx.kinetic_text(c, "5 m", W / 2, 300, 90, t - 1.4, fill=0xFFC93C), fx.kinetic_text(c, "YOUR SPEED", W / 2, 960, 64, t - 3.0, fill=0xFFFFFF)),
    "w_16": lambda c, t, d: fx.kinetic_text(c, "NOPE.", W / 2, 180, 120, t - 1.1, fill=0xFFFFFF),
    "e_01": lambda c, t, d: counter(c, 7, t - 0.3),
    "e_02": lambda c, t, d: badge(c, "+700% BREAD", t - 0.6, y=140, size=74),
    "e_03": lambda c, t, d: (badge(c, "12 TONNES", t - 0.3, x=560, y=170, size=70), badge(c, "= 2 ELEPHANTS", t - 1.0, x=1320, y=170, size=70, fill=0xFFFFFF)),
    "e_04": lambda c, t, d: badge(c, "x14", t - 0.3, x=W - 220, y=150, size=90),
    "e_05": lambda c, t, d: counter(c, 58, t - 0.3),
    "e_07": lambda c, t, d: badge(c, "BIGGEST MERRY-GO-ROUND EVER", t - 1.5, y=980, size=66, fill=0xFFFFFF),
    "e_10": lambda c, t, d: counter(c, 600, t - 0.3),
    "t_01": lambda c, t, d: counter(c, 4000, t - 0.8),
    "t_03": lambda c, t, d: badge(c, "CHIEF BRAM · CITY TRAFFIC", t - 0.6, y=980, size=60, fill=0xFFFFFF),
    "t_06": lambda c, t, d: (badge(c, "PHANTOM TRAFFIC JAM", t - 0.4, y=140, size=80, fill=0xFF5D6E), counter(c, 4000, 5.0, y=980)),
    "l_01": lambda c, t, d: badge(c, "1 HOUR LEFT", t - 1.5, y=980, size=72, fill=0xFFFFFF),
    "l_05": lambda c, t, d: badge(c, "YOU = LAST STOP", t - 0.5, y=980, size=72, fill=0xFFFFFF),
    "l_07": lambda c, t, d: badge(c, "LEAD THEM OUT", t - 1.8, y=980, size=72, fill=0xFFFFFF) if t > 1.8 else None,
    "l_09": lambda c, t, d: (badge(c, "8 KM", t - 0.3, x=600, y=200, size=90), badge(c, "60 MIN", t - 1.4, x=1320, y=200, size=90), badge(c, "WALKING: 5 KM/H", t - 3.0, y=980, size=70, fill=0xFFFFFF)),
    "l_10": lambda c, t, d: fx.kinetic_text(c, "STILL NOPE.", W / 2, 950, 70, t - 1.0, fill=0xFFC93C),
    "x_01": lambda c, t, d: counter(c, 4000, 5),
    "x_04": lambda c, t, d: badge(c, "EMPTY ROADS", t - 0.4, y=150, size=70, fill=0xFFFFFF),
    "x_11": lambda c, t, d: fx.kinetic_text(c, f"5:59:{57 + min(2, int(t / (d / 3.0))):02d}", W / 2, H / 2, 240, 0.3 + (t % (d / 3.0)), fill=0xFFC93C, rot=-3),
    "x_12": lambda c, t, d: fx.kinetic_text(c, "6:00:00", 1560, 560, 130, t - 1.4, fill=0xFFFFFF),
    "x_13": lambda c, t, d: badge(c, "40 YEARS · NEVER LATE", t - 0.2, y=980, size=96),
    "x_15": lambda c, t, d: badge(c, "REAL: BUSES CAN KNEEL", t - 1.0, y=150, size=66, fill=0xFFFFFF),
}

def find_frame(dirs, f):
    for d in dirs:
        for ext in ("png", "jpg"):
            p = os.path.join(d, f"f{f:04d}.{ext}")
            if os.path.exists(p) and os.path.getsize(p) > 0:
                return p
    return None

def main():
    out, dirs = sys.argv[1], sys.argv[2:]
    missing = [f for f in range(NF) if find_frame(dirs, f) is None and shot_of(f / FPS)["name"] != "end_card"]
    if missing:
        print("missing frames:", len(missing), missing[:20]);
        if os.environ.get("ALLOW_GAPS") != "1":
            sys.exit(1)
    from scene01 import logo
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-i", MIX, "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                          "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    last = None
    for f in range(NF):
        tg = f / FPS; s = shot_of(tg); t = tg - s["start"]
        surf = fx.surface(); c = surf.getCanvas(); c.clear(skia.Color(20, 18, 50))
        if s["name"] == "end_card":
            c.drawRect(skia.Rect(0, 0, W, H), fill_paint(0x262A63))
            k = max(0.0, min(1.0, t / 0.4)); logo(c, W / 2 + 140, H / 2, 2.6 * k * k * (3 - 2 * k))
        else:
            pth = find_frame(dirs, f) or last
            if pth:
                im = Image.open(pth).convert("RGBA").resize((W, H), Image.LANCZOS)
                img = skia.Image.fromarray(np.asarray(im).copy(), colorType=skia.kRGBA_8888_ColorType)
                c.drawImage(img, 0, 0); last = pth
            fn = OV.get(s["name"])
            if fn:
                fn(c, t, s["dur"])
            fx.vignette(c, 70)
        p.stdin.write(surf.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType).tobytes())
        if f % 240 == 0:
            print("merge", f, "/", NF, flush=True)
    p.stdin.close(); p.wait(); print("wrote", out)

if __name__ == "__main__":
    main()
