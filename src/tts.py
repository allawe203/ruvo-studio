"""Voice-over with Kokoro-82M (open-weights, Apache-2.0), run locally. No ElevenLabs.
Each script line -> one WAV, with per-line speed and pitch so the delivery keeps changing."""
import os, sys, json, subprocess
import numpy as np, soundfile as sf
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from ep01_script import L, VOICES
from kokoro_onnx import Kokoro

TTS = os.path.join(HERE, "..", "tts")
OUT = os.path.join(HERE, "..", "work", "vo")

def pitch_shift(x, sr, semis):
    if abs(semis) < 0.05:
        return x
    r = 2 ** (semis / 12)
    tmp_in, tmp_out = "/tmp/_ps_in.wav", "/tmp/_ps_out.wav"
    sf.write(tmp_in, x, sr)
    # resample to shift pitch, then atempo back to keep the timing
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", tmp_in, "-af",
                    f"asetrate={int(sr * r)},aresample={sr},atempo={1 / r:.5f}", tmp_out], check=True)
    y, _ = sf.read(tmp_out)
    return y

def trim(x, sr, thr=0.008):
    idx = np.where(np.abs(x) > thr)[0]
    if len(idx) == 0:
        return x
    a = max(0, idx[0] - int(0.02 * sr)); b = min(len(x), idx[-1] + int(0.06 * sr))
    return x[a:b]

def main(only=None):
    os.makedirs(OUT, exist_ok=True)
    k = Kokoro(os.path.join(TTS, "kokoro-v1.0.onnx"), os.path.join(TTS, "voices-v1.0.bin"))
    meta = {}
    for lid, sec, spk, text, speed, pitch, pause in L:
        if only and lid not in only:
            continue
        voice, base_p = VOICES[spk]
        s, sr = k.create(text, voice=voice, speed=speed, lang="en-us" if voice.startswith("a") else "en-gb")
        s = trim(np.asarray(s, dtype=np.float32), sr)
        s = pitch_shift(s, sr, base_p + pitch)
        s = s / (np.max(np.abs(s)) + 1e-9) * 0.9
        path = os.path.join(OUT, f"{lid}.wav")
        sf.write(path, s, sr)
        meta[lid] = dict(dur=len(s) / sr, pause=pause, speaker=spk, text=text)
        print(lid, f"{len(s) / sr:.2f}s", flush=True)
    if not only:
        json.dump(meta, open(os.path.join(OUT, "meta.json"), "w"), indent=1)

if __name__ == "__main__":
    main(sys.argv[1:] or None)
