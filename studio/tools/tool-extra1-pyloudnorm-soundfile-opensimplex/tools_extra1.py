"""CampoToolExtra1 — 3 tool mancanti extra per motore AION (zero spend).
1. pyloudnorm (MIT): misura/normalizza loudness ITU-R BS.1770, target -14 LUFS.
2. soundfile (BSD-3): I/O audio WAV/FLAC/OGG via libsndfile.
3. opensimplex (MIT): noise simplex 2D/3D/4D per pattern/texture procedurali.
Vendor: ~/workspace/aion-tool-extra1/vendor (fuori repo, rigenerabile con pip).
"""
import os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/aion-tool-extra1/vendor"))
import numpy as np
import pyloudnorm as pyln
import soundfile as sf
import opensimplex

def loudness_lufs(audio, rate=48000):
    return float(pyln.Meter(rate).integrated_loudness(np.asarray(audio, dtype=np.float64)))

def normalize_lufs(audio, rate=48000, target=-14.0, peak_cap=0.89):
    audio = np.asarray(audio, dtype=np.float64)
    before = loudness_lufs(audio, rate)
    out = pyln.normalize.loudness(audio, before, target)
    peak = float(np.max(np.abs(out))) if out.size else 0.0
    if peak > peak_cap:
        out = out * (peak_cap / peak)
    return out, before, loudness_lufs(out, rate)

def write_wav(path, audio, rate=48000):
    sf.write(path, np.asarray(audio, dtype=np.float32), rate, subtype="PCM_16")
    info = sf.info(path)
    return {"path": path, "rate": info.samplerate, "channels": info.channels,
            "frames": info.frames, "duration_s": round(info.frames / info.samplerate, 3)}

def fbm_noise(w, h, seed=20270102, octaves=4, scale=6.0):
    opensimplex.seed(seed)
    xs = np.linspace(0, scale, w, dtype=np.float64)
    ys = np.linspace(0, scale * h / w, h, dtype=np.float64)
    total = np.zeros((h, w)); amp, norm = 1.0, 0.0
    for o in range(octaves):
        total += amp * opensimplex.noise2array(xs * (2 ** o), ys * (2 ** o))
        norm += amp; amp *= 0.5
    n = total / norm
    return ((n - n.min()) / (n.max() - n.min() + 1e-9)).astype(np.float32)
