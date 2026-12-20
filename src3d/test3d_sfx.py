"""sound for the 10 s 3D test. RULE: no musical instruments. human sounds + nature + SFX only."""
import os, sys, subprocess
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from sfx import mix, lp_fft, whoosh, kick, thump, env_exp
SR = 48000; DUR = 10.0; N = int(SR * DUR)
rng = np.random.default_rng(5)
FPS, FREQ = 24, 1.85
CUTS = [2.5, 5.0, 7.5]
CACHE = "/tmp/t3d_audio"; os.makedirs(CACHE, exist_ok=True)
L_ = np.zeros(N); R_ = np.zeros(N)

def put(x, t, g=1.0, pan=0.0):
    i = int(t * SR); x = x[: max(0, N - i)]
    L_[i:i + len(x)] += x * g * (1 - max(0, pan)); R_[i:i + len(x)] += x * g * (1 + min(0, pan))

def noise(sec): return rng.standard_normal(int(sec * SR))
def fade(x, a, b):
    n = len(x); e = np.ones(n); na, nb = int(a * SR), int(b * SR)
    e[:na] = np.linspace(0, 1, na); e[n - nb:] = np.minimum(e[n - nb:], np.linspace(1, 0, nb)); return x * e

def engine(sec, f=42):
    t = np.arange(int(sec * SR)) / SR
    p = (np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.7 * t)) > 0.55).astype(float)
    return fade((lp_fft(p - p.mean(), fc_hi=320) * 0.6 + lp_fft(noise(sec), fc_hi=200) * 0.5) / 2, 0.3, 0.3)

def horn(sec, f=392):
    t = np.arange(int(sec * SR)) / SR
    x = np.sign(np.sin(2 * np.pi * f * t)) * 0.5 + np.sign(np.sin(2 * np.pi * f * 1.26 * t)) * 0.5
    return fade(lp_fft(x, fc_hi=2600) * 0.35, 0.01, 0.04)

def step(soft=1.0):
    x = lp_fft(noise(0.07), fc_lo=150, fc_hi=2500) * env_exp(int(0.07 * SR), 0.012)
    return mix(x * 0.7, kick(0.08, 120, 60, 0.015) * 0.5) * soft

def far(x, fc=1800):
    y = lp_fft(x, fc_lo=250, fc_hi=fc); d = int(0.045 * SR)
    z = np.zeros(len(y) + 3 * d); z[:len(y)] += y; z[d:d + len(y)] += y * 0.35; z[2 * d:2 * d + len(y)] += y * 0.15
    return z

def tts(lines):
    from kokoro_onnx import Kokoro
    kk = None; out = {}
    for k, (v, txt) in lines.items():
        p = os.path.join(CACHE, k + ".wav")
        if not os.path.exists(p):
            kk = kk or Kokoro(os.path.join(HERE, "..", "tts", "kokoro-v1.0.onnx"), os.path.join(HERE, "..", "tts", "voices-v1.0.bin"))
            s, sr = kk.create(txt, voice=v, speed=1.1, lang="en-us" if v.startswith("a") else "en-gb")
            sf.write(p + ".raw.wav", s, sr)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", p + ".raw.wav", "-ar", str(SR), "-ac", "1", p], check=True)
        out[k], _ = sf.read(p)
    return out

V = tts({"a": ("am_michael", "Look! Buses!"), "b": ("am_eric", "Whoa!"), "c": ("bm_george", "Hey, kid!"),
         "d": ("am_liam", "Look at him go!"), "e": ("am_onyx", "Go, go, go!"), "f": ("am_puck", "Ha ha!"),
         "ruvo": ("am_puck", "Here we go!")})

# city bed + wind
bed = lp_fft(noise(DUR), fc_hi=220) * 0.5 + lp_fft(noise(DUR), fc_lo=900, fc_hi=4000) * 0.05
put(bed, 0, 0.35, -0.1); put(bed[::-1].copy(), 0, 0.35, 0.1)
# bus engines (louder when close: shot 1 and 2, wide rumble in 3)
for i, (t0, t1, g, f, pan) in enumerate([(0, 2.6, 0.55, 42, 0.0), (2.4, 5.1, 0.6, 40, -0.4), (4.9, 7.6, 0.45, 44, 0.0), (4.9, 7.6, 0.35, 38, 0.3), (7.4, 10, 0.4, 42, -0.2)]):
    put(engine(t1 - t0, f), t0, g, pan)
# footsteps: two contacts per run cycle
t = 0.06
while t < DUR:
    near = 1.0 if (t < 5.0 or t > 7.5) else 0.35
    put(step(near), t, 0.55, 0.15 if int(t * 2 * FREQ) % 2 else -0.15)
    t += 1 / (2 * FREQ)
# whooshes on the cuts
for c in CUTS:
    put(whoosh(0.45, 300, 2600), c - 0.25, 0.55, 0.0)
# horns + air brakes
for t0, pan, f in [(1.1, 0.2, 392), (3.6, -0.5, 349), (5.8, 0.6, 415), (6.6, -0.6, 370)]:
    for st, du in [(0.0, 0.14), (0.26, 0.4)]:
        put(horn(du, f), t0 + st, 0.28, pan)
hiss = lp_fft(noise(0.8), fc_lo=2500, fc_hi=11000) * np.exp(-np.arange(int(0.8 * SR)) / SR / 0.3) * 0.5
put(hiss, 4.3, 0.35, -0.5)
# people on the sidewalks (men's voices only)
for k, t0, g, pan in [("a", 0.6, 0.30, 0.7), ("b", 1.9, 0.22, -0.6), ("c", 3.2, 0.32, 0.6), ("d", 4.2, 0.30, 0.5), ("e", 5.6, 0.20, -0.5), ("f", 6.5, 0.18, 0.4)]:
    put(far(V[k], 2600), t0, g * 1.6, pan)
put(V["ruvo"], 8.65, 0.55, 0.0)            # Ruvo, close-up, big grin
mx = np.stack([L_, R_], 1)
mx /= max(1e-6, np.abs(mx).max()) / 0.85
out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/r3/test3d.wav"
sf.write(out, mx, SR); print("ok", out)
