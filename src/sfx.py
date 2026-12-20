"""
Synthesized sound design for scene01 (no samples, no copyrighted audio).
Everything here is generated from noise and oscillators with numpy.
"""
import math, wave, sys, os
import numpy as np

SR = 48000
DUR = 10.0
N = int(SR * DUR)
rng = np.random.default_rng(7)

def env_exp(n, decay):
    t = np.arange(n) / SR
    return np.exp(-t / decay)

def mix(*sigs):
    n = max(len(x) for x in sigs); out = np.zeros(n)
    for x in sigs:
        out[:len(x)] += x
    return out

def place(buf, sig, t, gain=1.0, pan=0.0):
    i = int(t * SR)
    if i >= buf.shape[0]:
        return
    sig = sig[: buf.shape[0] - i]
    l = math.cos((pan + 1) * math.pi / 4); r = math.sin((pan + 1) * math.pi / 4)
    buf[i:i + len(sig), 0] += sig * gain * l
    buf[i:i + len(sig), 1] += sig * gain * r

def onepole_lp(x, fc):
    a = math.exp(-2 * math.pi * fc / SR)
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)):
        acc = (1 - a) * x[i] + a * acc; y[i] = acc
    return y

def lp_fft(x, fc_lo=None, fc_hi=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(f)
    if fc_hi is not None:
        m *= 1 / (1 + (f / fc_hi) ** 4)
    if fc_lo is not None:
        m *= 1 / (1 + (fc_lo / np.maximum(f, 1)) ** 4)
    return np.fft.irfft(X * m, len(x))

def noise(sec):
    return rng.standard_normal(int(sec * SR))

def sweep_bp(sec, f0, f1, q=3.0):
    """band-passed noise with a moving centre (STFT-ish, in blocks)"""
    n = int(sec * SR); x = noise(sec); out = np.zeros(n)
    blk = 1024
    for s in range(0, n, blk // 2):
        seg = x[s:s + blk]
        if len(seg) < 16:
            break
        w = np.hanning(len(seg))
        u = s / n
        fc = f0 * (f1 / f0) ** u
        X = np.fft.rfft(seg * w); f = np.fft.rfftfreq(len(seg), 1 / SR)
        m = np.exp(-((np.log(np.maximum(f, 1) / fc)) ** 2) * q)
        out[s:s + len(seg)] += np.fft.irfft(X * m, len(seg))
    return out / (np.max(np.abs(out)) + 1e-9)

def whoosh(sec=0.45, f0=300, f1=2500, shape=0.35):
    x = sweep_bp(sec, f0, f1)
    t = np.linspace(0, 1, len(x))
    e = np.where(t < shape, (t / shape) ** 2, ((1 - t) / (1 - shape)) ** 1.5)
    return x * e

def kick(sec=0.35, f0=130, f1=42, decay=0.12):
    t = np.arange(int(sec * SR)) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.04)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * np.exp(-t / decay)

def thump(sec=0.25, f0=90, decay=0.07):
    return mix(kick(sec, f0 * 1.6, f0 * 0.6, decay) * 0.9, lp_fft(noise(sec), fc_hi=900) * env_exp(int(sec * SR), 0.02) * 0.25)

def tap(sec=0.09):
    x = lp_fft(noise(sec), fc_lo=500, fc_hi=4000) * env_exp(int(sec * SR), 0.012)
    return mix(x * 0.6, kick(sec, 160, 80, 0.02) * 0.6)

def hat(sec=0.05):
    return lp_fft(noise(sec), fc_lo=7000) * env_exp(int(sec * SR), 0.01)

def crack(sec=0.4):
    x = noise(sec) * env_exp(int(sec * SR), 0.05)
    return lp_fft(x, fc_lo=1200, fc_hi=9000)

def boom(sec=2.2):
    t = np.arange(int(sec * SR)) / SR
    sub = np.sin(2 * np.pi * (38 + 60 * np.exp(-t / 0.06)) * t) * np.exp(-t / 0.6)
    rum = lp_fft(noise(sec), fc_hi=250) * np.exp(-t / 0.7) * 0.8
    return mix(sub * 1.2, rum, crack(sec) * 0.7)

def ting(sec=0.6, f=2600):
    t = np.arange(int(sec * SR)) / SR
    return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.5 * t)) * np.exp(-t / 0.15)

def pop(sec=0.18, f=520):
    t = np.arange(int(sec * SR)) / SR
    fr = f * (1 + 1.2 * np.exp(-t / 0.015))
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t / 0.05)

def heartbeat(sec=0.5):
    return kick(0.25, 70, 38, 0.09) * 1.0

def riser(sec, f0=200, f1=3000):
    x = sweep_bp(sec, f0, f1, q=2.0)
    t = np.linspace(0, 1, len(x))
    return x * t ** 1.8

def downer(sec=0.9):
    t = np.arange(int(sec * SR)) / SR
    f = 220 * np.exp(-t / 0.35) + 40
    return mix(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.5), lp_fft(noise(sec), fc_hi=400) * np.exp(-t / 0.3) * 0.6)

def saw(f, sec):
    t = np.arange(int(sec * SR)) / SR
    return 2 * ((t * f) % 1.0) - 1

def chord(freqs, sec, att=0.05, dec=1.2):
    t = np.arange(int(sec * SR)) / SR
    x = sum(lp_fft(saw(f, sec), fc_hi=2500) for f in freqs) / len(freqs)
    e = np.minimum(1, t / att) * np.exp(-t / dec)
    return x * e

def build(out_path):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from scene01 import CUTS, CAD, story_time, TO_S, FLIGHT

    buf = np.zeros((N, 2))
    # --- city ambience bed (dips during slow motion)
    amb = lp_fft(noise(DUR), fc_lo=80, fc_hi=1200) * 0.05
    t = np.arange(N) / SR
    duck = np.ones(N)
    s7 = CUTS[6]
    duck *= 1 - 0.85 * np.clip((t - (s7 + 0.42)) / 0.2, 0, 1) * np.clip(((s7 + 1.45) - t) / 0.2, 0, 1)
    buf[:, 0] += amb * duck; buf[:, 1] += np.roll(amb, 977) * duck
    # --- wind roar during the close-up
    wind = lp_fft(noise(1.2), fc_lo=200, fc_hi=1800)
    wind *= np.sin(np.linspace(0, np.pi, len(wind))) * 0.18
    place(buf, wind, CUTS[5] - 0.1, 1.0)

    # (no music: the old kick/hat/bass pulse was removed, see style-guide rule on instruments)

    # --- S1
    place(buf, whoosh(0.35, 400, 3000) * 0.35, CUTS[1] - 0.25)
    # --- S2 push-off
    pt = CUTS[1] + 0.38
    place(buf, thump(0.4, 70, 0.12) * 1.0, pt)
    place(buf, crack(0.5) * 0.45, pt)
    place(buf, whoosh(0.5, 250, 3500, 0.2) * 0.6, pt + 0.02, pan=0.5)
    # --- footsteps while running on screen
    def steps(t0, t1, gain, pan=0.0, offset_global=True):
        k0 = math.ceil(t0 * 2 * CAD); k1 = math.floor(t1 * 2 * CAD)
        for kk in range(k0, k1 + 1):
            place(buf, tap() * gain, kk / (2 * CAD), pan=pan * (1 if kk % 2 else -1))
    steps(CUTS[2], CUTS[3], 0.45, 0.2)
    # S4 approaching: grows louder
    k0 = math.ceil(CUTS[3] * 2 * CAD); k1 = math.floor(CUTS[4] * 2 * CAD)
    for kk in range(k0, k1 + 1):
        tt = kk / (2 * CAD); u = (tt - CUTS[3]) / (CUTS[4] - CUTS[3])
        place(buf, tap() * (0.2 + 0.7 * u ** 2), tt)
    for c_ in (CUTS[2], CUTS[3]):
        place(buf, whoosh(0.3, 500, 2500) * 0.3, c_ - 0.15)
    # whip pan
    place(buf, whoosh(0.45, 200, 5000, 0.5) * 0.9, CUTS[4] - 0.05, pan=-0.2)
    # text pops in S6
    place(buf, thump(0.25, 90, 0.05) * 0.4, CUTS[5] + 0.12)
    place(buf, whoosh(0.2, 800, 4000) * 0.25, CUTS[5] + 0.26)
    steps(CUTS[5], CUTS[6], 0.35)
    # --- S7 jump + slow-mo
    # convert story time -> screen time
    def screen_t(s):
        lo, hi = 0.0, 2.2
        for _ in range(40):
            mid = (lo + hi) / 2
            if story_time(mid) < s:
                lo = mid
            else:
                hi = mid
        return s7 + lo
    k0 = math.ceil(s7 * 2 * CAD); k1 = math.floor(screen_t(TO_S) * 2 * CAD)
    for kk in range(k0, k1 + 1):
        place(buf, tap() * 0.4, kk / (2 * CAD))
    tto = screen_t(TO_S)
    place(buf, thump(0.35, 80, 0.1) * 0.8, tto)
    place(buf, whoosh(0.6, 300, 1800, 0.3) * 0.5, tto)
    place(buf, lp_fft(whoosh(1.0, 900, 150, 0.2), fc_hi=1200) * 0.5, s7 + 0.42)
    place(buf, heartbeat() * 0.9, s7 + 0.70)
    place(buf, heartbeat() * 0.6, s7 + 0.84)
    place(buf, heartbeat() * 0.9, s7 + 1.18)
    place(buf, heartbeat() * 0.6, s7 + 1.32)
    # slow, low whoosh of the flip
    place(buf, lp_fft(whoosh(1.0, 120, 500, 0.5), fc_hi=900) * 0.6, s7 + 0.6)
    place(buf, riser(0.55, 300, 4000) * 0.6, s7 + 1.25)
    # --- S8 fall + impact
    place(buf, whoosh(0.3, 1500, 300, 0.7) * 0.5, CUTS[7])
    it = CUTS[7] + 0.22
    place(buf, boom(2.4) * 1.0, it)
    for q in range(10):
        place(buf, crack(0.06) * 0.08, it + 0.15 + q * 0.06, pan=(q % 3 - 1) * 0.6)
    # --- S9 title stings
    t9 = CUTS[8]
    place(buf, whoosh(0.3, 600, 3000) * 0.3, t9 - 0.1)
    place(buf, thump(0.3, 80, 0.08) * 0.6, t9 + 0.55)
    place(buf, whoosh(0.25, 600, 3500) * 0.3, t9 + 0.75)
    place(buf, whoosh(0.25, 900, 4500) * 0.3, t9 + 0.88)

    # soft limiter + fade out
    peak = np.max(np.abs(buf))
    buf = np.tanh(buf / peak * 1.6) / np.tanh(1.6) * 0.89
    fade = np.ones(N); fl = int(0.25 * SR); fade[-fl:] = np.linspace(1, 0, fl)
    buf *= fade[:, None]
    pcm = (buf * 32767).astype(np.int16)
    with wave.open(out_path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    print("wrote", out_path)

if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else "/tmp/scene01.wav")
