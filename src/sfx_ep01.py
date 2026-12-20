"""
Sound for episode 01. RULE: no musical instruments, no music beds, no melodic stings.
Only: voice-over, human sounds (crowd walla, cheers, gasps made with the local TTS voices),
natural ambience (city, wind, water, room tone) and sound effects (buses, brakes, doors,
horns, whistle, footsteps, whooshes, impacts, ticks).  Everything is synthesized here or
spoken by the local Kokoro model. No samples, no copyrighted audio.
"""
import os, sys, json, math, subprocess
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sfx import (mix, onepole_lp, lp_fft, sweep_bp, whoosh, kick, thump, tap, crack, boom, heartbeat, riser, env_exp)
import ep01
from ep01 import TL, SHOTS, DUR, META

SR = 48000
N = int(SR * (DUR + 0.5))
rng = np.random.default_rng(11)
OUTW = os.path.join(HERE, "..", "work", "ep01")
VO = os.path.join(HERE, "..", "work", "vo")
CACHE = "/tmp/ep01_audio"; os.makedirs(CACHE, exist_ok=True)

def noise(sec):
    return rng.standard_normal(int(sec * SR))

def load48(path):
    out = os.path.join(CACHE, os.path.basename(path).replace(".wav", "_48.wav"))
    if not os.path.exists(out):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", path, "-ar", str(SR), "-ac", "1", out], check=True)
    x, _ = sf.read(out)
    return x

class Bus:
    def __init__(self):
        self.vo = np.zeros((N, 2)); self.fx = np.zeros((N, 2)); self.amb = np.zeros((N, 2)); self.voice_env = np.zeros(N)
    def put(self, layer, sig, t, gain=1.0, pan=0.0):
        buf = getattr(self, layer)
        i = int(t * SR)
        if i >= N or i + len(sig) <= 0:
            return
        if i < 0:
            sig = sig[-i:]; i = 0
        sig = sig[: N - i]
        l = math.cos((pan + 1) * math.pi / 4); r = math.sin((pan + 1) * math.pi / 4)
        buf[i:i + len(sig), 0] += sig * gain * l
        buf[i:i + len(sig), 1] += sig * gain * r

B = Bus()
ST = {f.__name__: s for s, f in SHOTS}
def shot_span(name):
    for k, (s, f) in enumerate(SHOTS):
        if f.__name__ == name:
            return s, (SHOTS[k + 1][0] if k + 1 < len(SHOTS) else DUR)

def fade(x, a=0.02, b=0.05):
    n = len(x); e = np.ones(n)
    na, nb = min(n, int(a * SR)), min(n, int(b * SR))
    e[:na] = np.linspace(0, 1, na); e[n - nb:] = np.minimum(e[n - nb:], np.linspace(1, 0, nb))
    return x * e

# ------------------------------------------------------------------ sound sources
def engine(sec, f=42, rough=0.5):
    """diesel idle: low pulse train + filtered rumble"""
    t = np.arange(int(sec * SR)) / SR
    pulse = (np.sin(2 * np.pi * f * t) > 0.6).astype(float)
    pulse = lp_fft(pulse - pulse.mean(), fc_hi=300)
    rum = lp_fft(noise(sec), fc_hi=180) * rough
    return fade((pulse * 0.6 + rum) / 2.0, 0.3, 0.4)

def brake_hiss(sec=0.9):
    x = lp_fft(noise(sec), fc_lo=2500, fc_hi=11000)
    t = np.arange(len(x)) / SR
    return x * np.minimum(1, t / 0.02) * np.exp(-t / 0.35) * 0.6

def door(sec=0.7):
    hs = lp_fft(noise(0.45), fc_lo=1500, fc_hi=8000) * np.exp(-np.arange(int(0.45 * SR)) / SR / 0.15)
    return mix(hs * 0.5, np.concatenate([np.zeros(int(0.38 * SR)), thump(0.25, 70, 0.06)]) * 0.9)

def horn(sec, f=392):
    """bus horn: two detuned buzzy tones (a vehicle horn, not an instrument)"""
    t = np.arange(int(sec * SR)) / SR
    x = np.sign(np.sin(2 * np.pi * f * t)) * 0.5 + np.sign(np.sin(2 * np.pi * f * 1.26 * t)) * 0.5
    x = lp_fft(x, fc_hi=2600)
    return fade(x * 0.35, 0.01, 0.04)

def honk_pattern(t0, gain=1.0, pan=0.0, f=392):
    for st, du in [(0.0, 0.16), (0.30, 0.16), (0.60, 0.62)]:
        B.put("fx", horn(du, f), t0 + st, gain, pan)

def whistle(sec=0.55):
    """referee whistle: ~2.9 kHz tone with a fast pea trill"""
    t = np.arange(int(sec * SR)) / SR
    trill = 0.55 + 0.45 * np.sin(2 * np.pi * 38 * t)
    x = np.sin(2 * np.pi * (2900 + 60 * np.sin(2 * np.pi * 38 * t)) * t) * trill
    x += lp_fft(noise(sec), fc_lo=2000, fc_hi=6000) * 0.15
    return fade(x * 0.32, 0.01, 0.06)

def step(soft=1.0):
    x = lp_fft(noise(0.07), fc_lo=150, fc_hi=2500) * env_exp(int(0.07 * SR), 0.012)
    return mix(x * 0.7, kick(0.08, 120, 60, 0.015) * 0.5) * soft

def tick():
    return lp_fft(noise(0.03), fc_lo=2500) * env_exp(int(0.03 * SR), 0.004) * 0.6

def clack():          # ticket punch: two clicks
    return mix(tick() * 1.2, np.concatenate([np.zeros(int(0.06 * SR)), tap(0.09)]))

def hydraulic(sec=1.0):
    x = lp_fft(noise(sec), fc_lo=600, fc_hi=5000)
    t = np.arange(len(x)) / SR
    return x * np.minimum(1, t / 0.05) * np.exp(-t / 0.4) * 0.45

def wind(sec, strength=1.0):
    x = noise(sec); out = np.zeros_like(x); blk = 4096
    for s in range(0, len(x), blk):
        u = s / SR
        fc = 380 + 260 * math.sin(u * 0.7) + 120 * math.sin(u * 1.9)
        out[s:s + blk] = lp_fft(x[s:s + blk], fc_lo=fc * 0.5, fc_hi=fc * 1.6)
    g = 0.6 + 0.4 * np.sin(np.arange(len(x)) / SR * 0.5)
    return out * g * strength * 0.5

def city_bed(sec):
    rum = lp_fft(noise(sec), fc_hi=220) * 0.5
    hiss = lp_fft(noise(sec), fc_lo=900, fc_hi=4000) * 0.05
    return rum + hiss

def room(sec):
    return lp_fft(noise(sec), fc_hi=600) * 0.08

def water(sec):
    x = lp_fft(noise(sec), fc_lo=300, fc_hi=1500)
    g = 0.5 + 0.5 * np.abs(np.sin(np.arange(len(x)) / SR * 2.1))
    return x * g * 0.15

def meow(sec=0.55, f0=520):
    """cat: harmonic voice with a rising/falling pitch and a moving formant"""
    t = np.arange(int(sec * SR)) / SR
    f = f0 * (1 + 0.45 * np.sin(np.pi * t / sec)) * (1 - 0.2 * t / sec)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = sum(np.sin(ph * k) / k for k in range(1, 9))
    x = lp_fft(x, fc_lo=300, fc_hi=2800)
    return fade(x * 0.25, 0.04, 0.12)

def hum_voice(sec, notes, vib=5.0, breath=0.12):
    """a soft hummed "ooh" (human voice, not an instrument): glottal pulses through the
    formants of the vowel u, slow vibrato, breath noise. notes: [(t0, t1, hz)]"""
    n = int(sec * SR); t = np.arange(n) / SR
    f = np.zeros(n)
    for a, b, hz in notes:
        i0, i1 = int(a * SR), min(n, int(b * SR))
        f[i0:i1] = hz
    # glide between notes (portamento), like a person humming
    k = int(0.18 * SR); ker = np.ones(k) / k
    f = np.convolve(np.pad(f, (k, k), mode="edge"), ker, mode="same")[k:-k]
    f = f * (1 + 0.006 * np.sin(2 * np.pi * vib * t))
    ph = np.cumsum(f) / SR
    src = sum(np.sin(2 * np.pi * ph * h) / (h ** 1.15) for h in range(1, 14))
    src += noise(sec) * breath
    v = lp_fft(src, fc_lo=180, fc_hi=1100) * 0.7 + lp_fft(src, fc_lo=700, fc_hi=1000) * 0.4   # F1 ~ 320 Hz, F2 ~ 850 Hz ("ooh")
    env = np.zeros(n)
    for a, b, hz in notes:
        i0, i1 = int(a * SR), min(n, int(b * SR))
        L = i1 - i0
        if L > 0:
            e = np.sin(np.linspace(0, np.pi, L)) ** 0.6
            env[i0:i1] = np.maximum(env[i0:i1], e)
    return v * env

def pigeons(sec=0.8):
    x = noise(sec); t = np.arange(len(x)) / SR
    flap = (np.sin(2 * np.pi * 9 * t) > 0.3).astype(float)
    return lp_fft(x, fc_lo=500, fc_hi=3500) * flap * np.exp(-t / 0.4) * 0.5

def far_honk(t0, gain=0.12):
    f = rng.choice([330, 370, 415, 440])
    B.put("amb", lp_fft(horn(rng.uniform(0.15, 0.45), f), fc_hi=1500), t0, gain, rng.uniform(-0.9, 0.9))

# ------------------------------------------------------------------ human sounds made with the local TTS (male voices only)
def tts_bank():
    path = os.path.join(CACHE, "walla.json")
    lines = {
        "w1": ("am_michael", "Look at that!"), "w2": ("am_eric", "Are those buses?"), "w3": ("bm_daniel", "No way."),
        "w4": ("am_adam", "Excuse me, excuse me."), "w5": ("bm_lewis", "Morning!"), "w6": ("am_onyx", "Where are they going?"),
        "w7": ("am_echo", "Is that a kid?"), "w8": ("bm_fable", "Unbelievable."), "w9": ("am_liam", "Hey, my bus!"),
        "w10": ("am_fenrir", "What is happening?"),
        "c1": ("am_michael", "Yeah!"), "c2": ("am_eric", "Woo hoo!"), "c3": ("bm_daniel", "Hooray!"), "c4": ("am_adam", "Yes!"),
        "c5": ("am_onyx", "Grandpa Bo!"), "c6": ("am_echo", "Yeah!"), "c7": ("bm_fable", "Bravo!"), "c8": ("am_liam", "Woo!"),
        "g1": ("am_michael", "Whoa."), "g2": ("am_eric", "Oh!"), "g3": ("bm_daniel", "Huh?"), "g4": ("am_adam", "Oh no."),
        "l1": ("am_puck", "Ha ha!"), "l2": ("am_echo", "Ha ha ha!"),
        "r1": ("am_michael", "Look! Buses!"), "r2": ("bm_george", "Hey, kid!"), "r3": ("am_eric", "Wow!"), "r4": ("am_adam", "Run!"),
        "r5": ("am_onyx", "Go, go, go!"), "r6": ("bm_lewis", "Coming through!"), "r7": ("am_echo", "Whoa, whoa!"), "r8": ("bm_daniel", "Excuse me!"),
        "r9": ("am_liam", "Look at him go!"), "r10": ("am_fenrir", "Oh, come on!"), "r11": ("am_puck", "Yes!"), "r12": ("bm_fable", "My goodness."),
        "r13": ("am_michael", "Hello?"), "r14": ("am_eric", "Is this a parade?"), "r15": ("am_adam", "Honk honk!"), "r16": ("bm_george", "Good morning!"),
    }
    out = {}
    need = [k for k in lines if not os.path.exists(os.path.join(CACHE, f"tts_{k}.wav"))]
    if need:
        from kokoro_onnx import Kokoro
        kk = Kokoro(os.path.join(HERE, "..", "tts", "kokoro-v1.0.onnx"), os.path.join(HERE, "..", "tts", "voices-v1.0.bin"))
        for k in need:
            v, txt = lines[k]
            s, sr = kk.create(txt, voice=v, speed=1.1, lang="en-us" if v.startswith("a") else "en-gb")
            sf.write(os.path.join(CACHE, f"tts_{k}_raw.wav"), s, sr)
            subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", os.path.join(CACHE, f"tts_{k}_raw.wav"), "-ar", str(SR), "-ac", "1",
                            os.path.join(CACHE, f"tts_{k}.wav")], check=True)
    for k in lines:
        x, _ = sf.read(os.path.join(CACHE, f"tts_{k}.wav"))
        out[k] = x
    return out

def far(x, fc=1800):
    """push a voice into the distance: band-limit + small room smear"""
    y = lp_fft(x, fc_lo=250, fc_hi=fc)
    d = int(0.045 * SR)
    z = np.zeros(len(y) + 3 * d); z[:len(y)] += y; z[d:d + len(y)] += y * 0.35; z[2 * d:2 * d + len(y)] += y * 0.15
    return z

def walla(t0, t1, gain=0.12, bank=None, keys=None):
    keys = keys or [f"w{i}" for i in range(1, 11)]
    t = t0 + rng.uniform(0.1, 0.6)
    while t < t1 - 0.6:
        k = keys[rng.integers(len(keys))]
        B.put("amb", far(bank[k]), t, gain * rng.uniform(0.6, 1.0), rng.uniform(-0.8, 0.8))
        t += rng.uniform(0.9, 2.2)

def cheer(t0, n=18, gain=0.2, bank=None, spread=1.4):
    for i in range(n):
        k = f"c{1 + i % 8}"
        x = bank[k]
        sh = 2 ** (rng.uniform(-3, 3) / 12)          # crude pitch variety by resampling
        idx = np.arange(0, len(x) - 1, sh)
        y = np.interp(idx, np.arange(len(x)), x)
        B.put("fx", far(y, 3200), t0 + rng.uniform(0, spread), gain * rng.uniform(0.5, 1.0), rng.uniform(-0.9, 0.9))

# ------------------------------------------------------------------ build
def build():
    bank = tts_bank()
    # 1) voice-over (and record where voice is, for ducking)
    for lid, t0, m in TL.items:
        x = load48(os.path.join(VO, f"{lid}.wav"))
        pan = {"N": 0.0, "Y": 0.08, "G": -0.12, "C": 0.1, "D": -0.1, "A": 0.0, "K": 0.12}.get(m["speaker"], 0)
        B.put("vo", x, t0, 1.0, pan)
        i0 = int(t0 * SR); B.voice_env[i0:i0 + len(x)] = 1.0

    def span(a, b):
        return shot_span(a)[0], shot_span(b)[1]

    # 2) ambience beds per section
    beds = [
        (span("c_01", "c_03"), lambda s: wind(s, 0.8) + water(s), 0.55),
        (span("c_04", "c_06"), city_bed, 0.6),
        (span("p_01", "p_05"), lambda s: room(s) * 0.6 + wind(s, 0.2), 0.5),
        (span("w_01", "w_07"), room, 0.6),
        (span("w_08", "w_16"), city_bed, 0.6),
        (span("e_01", "e_12"), city_bed, 0.7),
        (span("t_01", "t_09"), city_bed, 0.8),
        (span("l_01", "l_09"), lambda s: wind(s, 1.0) + water(s), 0.7),
        (span("l_10", "x_11"), city_bed, 0.6),
        (span("x_12", "z_03"), lambda s: room(s) * 1.5 + city_bed(s) * 0.4, 0.6),
        (span("z_04", "z_06"), city_bed, 0.5),
    ]
    for (a, b), fn, g in beds:
        sig = fade(fn(b - a + 0.4), 0.25, 0.4)
        B.put("amb", sig, a - 0.2, g * 0.5, 0.0)
        B.put("amb", np.roll(sig, int(0.013 * SR)), a - 0.2, g * 0.35, 0.6)

    # crowd walla in the busy street shots
    for a, b in [span("c_04", "c_06"), span("w_08", "w_16"), span("e_01", "e_04"), span("e_09", "e_12"), span("t_03", "t_05"), span("x_02", "x_04")]:
        walla(a, b, 0.10, bank)
    # kitchen: kettle + clock
    a, b = span("w_01", "w_07")
    k = lp_fft(noise(b - a), fc_lo=3000, fc_hi=9000) * np.linspace(0.0, 0.05, int((b - a) * SR))
    B.put("amb", k, a, 1.0, 0.5)
    tt = a
    while tt < b:
        B.put("amb", tick(), tt, 0.25, -0.5); tt += 1.0

    # 3) buses: engine drones wherever buses are on screen
    eng_shots = ["c_01", "c_02", "c_03", "c_04", "c_06", "w_08", "w_10", "w_11", "w_12", "w_15", "w_16", "e_01", "e_06", "e_11", "e_12",
                 "t_03", "t_05", "t_06a", "t_09", "l_01", "l_03", "x_01", "x_02", "x_03", "x_09", "x_10", "x_12", "x_13", "x_15", "x_16", "z_03", "z_04"]
    for nme in eng_shots:
        a, b = shot_span(nme)
        many = nme in ("c_01", "c_04", "e_11", "x_01", "x_02", "x_09", "x_15", "z_03")
        e = engine(b - a + 0.3, f=38 + rng.uniform(-3, 4), rough=0.9 if many else 0.5)
        B.put("fx", e, a - 0.1, 0.45 if many else 0.3, rng.uniform(-0.4, 0.4))
    # map shots: a big city-wide rumble that grows with the count
    for nme, g in [("c_05", 0.5), ("e_05", 0.25), ("e_07", 0.3), ("e_10", 0.45), ("t_06", 0.5), ("t_07", 0.55), ("l_05", 0.35), ("l_07", 0.3), ("l_09", 0.3), ("x_05", 0.55), ("x_07", 0.4)]:
        a, b = shot_span(nme)
        B.put("fx", fade(lp_fft(noise(b - a + 0.3), fc_hi=140), 0.2, 0.3), a - 0.1, g)

    # 4) story sound effects
    s = ST
    honk_pattern(TL.E("w7") + 0.2, 0.55, 0.3)                           # Grandpa's goodbye honk (setup)
    B.put("fx", brake_hiss(), s["w_10"] + 1.5, 0.7, 0.3)               # first bus stops at you
    B.put("fx", brake_hiss(0.6), s["w_12"] + 0.02, 0.6, -0.3)          # it stops when you stop
    B.put("fx", door(), s["w_16"] + 0.75, 0.9, 0.0)                    # door closes: NOPE
    B.put("fx", door(), s["l_10"] + 0.55, 0.9, 0.0)                    # callback
    B.put("fx", clack(), s["w_06"] + 0.6, 0.9, 0.1)                    # star punched
    B.put("fx", clack(), s["z_01"] + 1.6, 0.9, 0.1)                    # second star
    for nme in ["e_02"]:
        B.put("fx", tick(), s[nme] + 0.6, 0.5)
    # elephants tiptoe: soft heavy taps
    a, b = shot_span("e_04"); tt = a + 0.2
    while tt < b:
        B.put("fx", lp_fft(step(1.0), fc_hi=500) * 1.4, tt, 0.6, rng.uniform(-0.6, 0.6)); tt += 0.28
    # merry-go-round: buses swish past
    a, b = shot_span("e_06")
    for k in range(int((b - a) / 0.55)):
        B.put("fx", whoosh(0.5, 200, 1400), a + k * 0.55, 0.35, (-1) ** k * 0.7)
    B.put("fx", far(bank["l1"], 4000), s["e_08"] - 0.3, 0.25, 0.4)
    # news sting (noise swoosh only, no tones)
    B.put("fx", riser(0.6, 400, 5000), s["t_01"] - 0.6, 0.35)
    B.put("fx", thump(0.3, 80, 0.08), s["t_01"], 0.6)
    # whistle before every Chief sentence
    B.put("fx", whistle(0.6), s["t_02"] + 0.25, 0.75, 0.2)
    B.put("fx", whistle(0.35), TL.S("t4") - 0.45, 0.7, 0.2)
    B.put("fx", whistle(0.35), TL.S("x2") - 0.4, 0.7, -0.2)
    # you stop -> buses brake one after another, then the phantom wave
    for i in range(6):
        B.put("fx", brake_hiss(0.7), s["t_05"] + 0.2 + i * 0.15, 0.55 * (1 - i * 0.1), -0.6 + i * 0.2)
    for i in range(14):
        B.put("fx", brake_hiss(0.6), s["t_06a"] + i * 0.22, 0.45 * (1 - i * 0.05), 0.6 - i * 0.09)
    for i in range(10):
        B.put("fx", far(brake_hiss(0.5), 4000), s["t_06"] + 0.4 + i * 0.4, 0.4, rng.uniform(-0.8, 0.8))
    a, b = shot_span("t_08")
    for k in ["g4", "g3", "w10"]:
        B.put("amb", far(bank[k]), a + rng.uniform(0.3, b - a - 1), 0.16, rng.uniform(-0.7, 0.7))
    B.put("fx", boom(1.6) * 0.5, s["t_09"], 0.5)                         # the reveal: bus 42 stuck
    # low point: heartbeat under the long silent shot
    a, b = shot_span("l_02"); tt = a + 0.3
    while tt < b - 0.3:
        B.put("fx", heartbeat(), tt, 0.35); B.put("fx", heartbeat(), tt + 0.28, 0.22); tt += 1.15
    # Grandpa's footsteps along the bridge, then sitting
    a, b = shot_span("l_03"); tt = a + 0.2
    while tt < a + (b - a) * 0.8:
        B.put("fx", step(0.6), tt, 0.45, -0.3); tt += 0.36
    B.put("fx", thump(0.2, 90, 0.05), a + (b - a) * 0.8, 0.4)
    # realisation + stand up
    B.put("fx", riser(1.4, 300, 4000), s["l_07"] + 0.2, 0.25)
    B.put("fx", whoosh(0.4), s["l_08"], 0.4)
    # footsteps: walking & running shots
    walk_shots = ["c_01", "c_02", "c_03", "c_06", "w_11", "w_15", "e_01", "e_04", "e_12"]
    run_shots = ["c_04", "e_11", "l_11", "x_01", "x_02", "x_03", "x_09"]
    for nme in walk_shots:
        a, b = shot_span(nme); tt = a + 0.1
        while tt < b:
            B.put("fx", step(0.7), tt, 0.4, 0.1); tt += 1 / 3.2
    for nme in run_shots:
        a, b = shot_span(nme); tt = a + 0.05
        rate = 6.0 if nme != "x_09" else 5.0
        while tt < b:
            B.put("fx", step(1.0), tt, 0.55, 0.1); tt += 1 / rate
    # whooshes on the fast cuts (cold open + climax), not on every cut
    for nme in ["c_02", "c_03", "c_04", "c_05", "c_06", "p_04", "x_01", "x_02", "x_03", "x_04", "x_05", "x_09", "x_10", "e_09"]:
        B.put("fx", whoosh(0.4, 250, 3200), s[nme] - 0.22, 0.35, rng.uniform(-0.5, 0.5))
    B.put("fx", whoosh(0.6, 200, 2000), s["e_05"] - 0.3, 0.3)
    # chief circling + dizzy
    a, b = shot_span("x_07")
    for k in range(int((b - a) / 0.4)):
        B.put("fx", whoosh(0.35, 300, 2400), a + k * 0.4, 0.28, math.sin(k * 1.3))
    B.put("fx", far(bank["g1"], 3000), s["x_08"] + 0.3, 0.3, 0.0)
    # countdown: clock ticks every second 5:59:57..59, heartbeat under, then 6:00 impact
    a, b = shot_span("x_11")
    for k in range(3):
        B.put("fx", tick() * 2.0, a + k * (b - a) / 3.2, 0.8)
        B.put("fx", heartbeat(), a + k * (b - a) / 3.2 + 0.05, 0.45)
    B.put("fx", brake_hiss(1.0), s["x_12"] + 1.3, 0.7, 0.0)
    B.put("fx", boom(2.0) * 0.6, s["x_12"] + 1.4, 0.55)
    cheer(s["x_12"] + 1.5, 22, 0.22, bank, 1.6)
    cheer(s["x_13"] + 0.1, 14, 0.15, bank, 1.2)
    # kneel: hydraulic sighs travelling across the lot
    for row in range(3):
        for k in range(7):
            B.put("fx", hydraulic(0.9), s["x_15"] + 0.8 + k * 0.12 + row * 0.2, 0.28, -0.8 + k * 0.26)
    B.put("fx", hydraulic(1.1), s["x_16"] + 0.05, 0.6, -0.3)
    cheer(s["x_16"] + 1.0, 10, 0.12, bank, 2.0)
    # 4,000 buses honk Grandpa home: beep beep beeeep (story payoff of the setup honk)
    for k in range(9):
        honk_pattern(s["x_17"] - 0.005 * k, 0.16, -0.8 + 0.2 * k, f=360 + 14 * k)
    honk_pattern(s["x_17"], 0.3, 0.0, 392)
    cheer(s["x_17"] + 1.8, 18, 0.18, bank, 1.0)
    # ending: engines switch off one by one (soft clunks), next morning, cats
    a, b = shot_span("z_03")
    for k in range(8):
        B.put("fx", thump(0.2, 60, 0.05) * 0.6, a + 0.8 + k * 0.55, 0.35, -0.7 + k * 0.2)
    B.put("fx", brake_hiss(0.6), s["z_04"] + 1.0, 0.5, 0.3)
    B.put("fx", door(), s["z_04"] + 1.7, 0.5, 0.3)
    for k in range(7):
        B.put("fx", meow(0.5, 480 + 40 * k), s["z_06"] + 0.85 + k * 0.25, 0.25, -0.8 + k * 0.25)
    # counter changes: soft tick + whoosh
    for nme in ["c_06", "e_01", "e_05", "e_10", "t_01"]:
        B.put("fx", tick() * 1.6, s[nme] + 0.3, 0.6, 0.6)

    # ---------------- v2: a much livelier world ----------------
    allr = [f"r{i}" for i in range(1, 17)]
    # denser walla everywhere people are on screen, plus reactions that fit the moment
    for a, b in [span("c_04", "c_06"), span("w_08", "w_16"), span("e_01", "e_12"), span("t_03", "t_09"), span("x_02", "x_06"), span("z_04", "z_06")]:
        walla(a, b, 0.13, bank)
        walla(a, b, 0.09, bank, keys=allr)
    for nme, keys in [("c_04", ["r1", "r7"]), ("w_10", ["r13"]), ("w_11", ["g3"]), ("e_01", ["r14", "r1"]), ("e_02", ["l1", "r11"]),
                      ("e_04", ["l2", "r12"]), ("e_06", ["l1", "l2", "r3"]), ("e_11", ["r6", "r8"]), ("t_03", ["g2"]), ("t_05", ["g4"]),
                      ("x_02", ["r5", "r9"]), ("x_03", ["r4", "r6"]), ("x_04", ["r3"]), ("x_06", ["r10"]), ("x_08", ["l2"]),
                      ("x_09", ["r5", "r11"]), ("z_04", ["r16"])]:
        a, b = shot_span(nme)
        for j, k in enumerate(keys):
            B.put("fx", far(bank[k], 3400), a + 0.2 + j * (b - a) / (len(keys) + 0.5), 0.22, rng.uniform(-0.7, 0.7))
    # chanting crowd behind the climax run
    a, b = span("x_02", "x_09")
    tt = a
    while tt < b:
        B.put("amb", far(bank["r5"], 2600), tt, 0.10, rng.uniform(-0.8, 0.8)); tt += rng.uniform(0.8, 1.4)
    # distant honks + pigeons + air-brake sighs in every city section
    for a, b in [span("c_04", "c_06"), span("w_08", "w_16"), span("e_01", "e_12"), span("t_01", "t_09"), span("x_02", "x_11"), span("z_04", "z_06")]:
        tt = a + rng.uniform(0.5, 2.0)
        while tt < b:
            r_ = rng.random()
            if r_ < 0.5:
                far_honk(tt, 0.10)
            elif r_ < 0.75:
                B.put("amb", pigeons(), tt, 0.25, rng.uniform(-0.8, 0.8))
            else:
                B.put("amb", far(brake_hiss(0.5), 5000), tt, 0.22, rng.uniform(-0.8, 0.8))
            tt += rng.uniform(1.2, 3.0)
    # louder, continuous bus idle under every shot that shows a bus close by
    for nme in ["p_01", "p_03", "w_09", "w_13", "w_14", "t_08", "t_09", "x_12", "x_16"]:
        a, b = shot_span(nme)
        B.put("fx", engine(b - a + 0.3, f=36 + rng.uniform(-2, 4), rough=0.7), a - 0.1, 0.42, 0.0)
    # the news room murmur
    a, b = shot_span("t_01")
    walla(a, b, 0.07, bank, keys=["w2", "w6", "w10"])

    # ---------------- v2: the low point gets a sad bed (no instruments) ----------------
    a, b = span("l_01", "l_09")
    dur = b - a
    # slow descending hum (two voices a third apart), entering softly, leaving before the run
    seq = [220.0, 196.0, 174.6, 164.8, 174.6, 146.8]
    step_ = dur / len(seq)
    notes1 = [(i * step_, (i + 1) * step_ + 0.25, f) for i, f in enumerate(seq)]
    notes2 = [(i * step_ + 0.4, (i + 1) * step_ + 0.4, f * 0.84) for i, f in enumerate(seq)]
    hv = hum_voice(dur + 1.0, notes1) * 0.55 + hum_voice(dur + 1.0, notes2, vib=4.3) * 0.35
    hv = fade(hv, 1.8, 2.2)
    d1 = int(0.11 * SR); d2 = int(0.23 * SR)
    rev = hv.copy(); rev[d1:] += hv[:-d1] * 0.35; rev[d2:] += hv[:-d2] * 0.22       # soft room
    B.put("amb", rev, a + 0.3, 0.55, -0.15)
    B.put("amb", np.roll(rev, int(0.017 * SR)), a + 0.3, 0.45, 0.25)
    # slow heartbeat through the whole low point, distant city hush, a long wind gust
    tt = a + 0.5
    while tt < b - 0.5:
        B.put("fx", heartbeat() * 0.7, tt, 0.25); B.put("fx", heartbeat() * 0.45, tt + 0.3, 0.18); tt += 1.35
    B.put("amb", fade(lp_fft(noise(dur), fc_hi=300) * 0.4, 1.0, 1.5), a, 0.35)
    B.put("amb", fade(wind(dur, 1.3), 1.5, 1.5), a, 0.35, 0.5)
    # the run starts: hum gone, energy back
    B.put("fx", riser(1.0, 250, 3500), shot_span("l_11")[0] - 0.6, 0.35)

    # 5) mix: duck ambience/fx under the voice
    w = int(0.25 * SR); cs = np.cumsum(np.concatenate([[0], B.voice_env]))
    env = np.clip((cs[w:] - cs[:-w]) / w * 1.6, 0, 1); env = np.concatenate([env, np.zeros(N - len(env))])
    env = np.roll(env, -w // 2)
    duck = 1.0 - 0.45 * np.clip(env, 0, 1)
    duck_fx = 1.0 - 0.25 * np.clip(env, 0, 1)
    out = B.vo * 1.0 + B.amb * duck[:, None] * 1.15 + B.fx * duck_fx[:, None] * 1.05
    out = out / (np.max(np.abs(out)) + 1e-9) * 0.9
    raw = os.path.join(OUTW, "ep01_mix_raw.wav")
    sf.write(raw, out, SR)
    fin = os.path.join(OUTW, "ep01_mix.wav")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", str(SR), fin], check=True)
    # stems for QC
    sf.write(os.path.join(OUTW, "stem_vo.wav"), B.vo, SR)
    print("ok", fin)

if __name__ == "__main__":
    build()
