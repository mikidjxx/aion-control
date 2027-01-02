#!/usr/bin/env python3
"""AION Grafica3D1 post: grade, braci, prima/dopo, contact, video, gate."""
import json, math, os, random, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(BASE)  # your_files
PREFIX = os.path.join(OUT, "aion-grafica3d1")

def grade(im):
    im = im.resize((540, 960), Image.LANCZOS)
    im = ImageEnhance.Color(im).enhance(1.28)
    im = ImageEnhance.Contrast(im).enhance(1.08)
    im = im.filter(ImageFilter.UnsharpMask(2, 80, 2))
    return im

def embers(im, t):
    rng = random.Random(42)
    glow = Image.new("RGB", im.size, (0, 0, 0))
    d = ImageDraw.Draw(glow)
    for i in range(70):
        x0, sp, ph = rng.random(), rng.uniform(0.25, 0.7), rng.random()
        y = 1.0 - ((t * sp + ph) % 1.0)
        x = x0 + 0.03 * math.sin(t * 6 + ph * 20)
        r = rng.uniform(1.2, 3.2)
        c = (255, int(120 + 100 * rng.random()), 30)
        d.ellipse([x*540-r, y*960-r, x*540+r, y*960+r], fill=c)
    glow = glow.filter(ImageFilter.GaussianBlur(3))
    return Image.fromarray(np.clip(np.asarray(im, float) + np.asarray(glow, float) * 0.8, 0, 255).astype(np.uint8))

def metrics(im):
    a = np.asarray(im, float) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).mean())
    g = a.mean(2)
    grad = float(np.abs(np.diff(g, axis=1)).mean() + np.abs(np.diff(g, axis=0)).mean()) / 2
    con = float(g.std())
    return {"saturazione": round(sat, 4), "dettaglio_gradiente": round(grad, 4), "contrasto": round(con, 4)}

frames = sorted(f for f in os.listdir(os.path.join(BASE, "frames_full")) if f.endswith(".ppm"))
print("frame nativi:", len(frames))
graded_dir = os.path.join(BASE, "frames_graded")
os.makedirs(graded_dir, exist_ok=True)
diffs, prev = [], None
for i, f in enumerate(frames):
    im = grade(Image.open(os.path.join(BASE, "frames_full", f)))
    im = embers(im, i / max(1, len(frames) - 1))
    im.save(os.path.join(graded_dir, f"f{i:03d}.png"))
    a = np.asarray(im, float)
    if prev is not None:
        diffs.append(float(np.abs(a - prev).mean()))
    prev = a

# prima/dopo: flat (niente ombre/AO/bump/rim/grade) vs full stessa posa
before = Image.open(os.path.join(BASE, "still_flat.png"))
after = grade(Image.open(os.path.join(BASE, "frames_full", frames[len(frames)//3])))
after = embers(after, 0.35)
pd = Image.new("RGB", (1080, 960))
pd.paste(before, (0, 0)); pd.paste(after, (540, 0))
pd.save(PREFIX + "-prima-dopo.png")

# contact 6 frame
idx = [round(i*(len(frames)-1)/5) for i in range(6)]
contact = Image.new("RGB", (540 * 3, 960 * 2))
for k, i in enumerate(idx):
    contact.paste(Image.open(os.path.join(graded_dir, f"f{i:03d}.png")), ((k % 3) * 540, (k // 3) * 960))
contact.resize((810, 960), Image.LANCZOS).save(PREFIX + "-contact.png")

# audio synth originale: ruggito + chest-beat, loudnorm -14 LUFS
sr = 48000
t = np.arange(sr * 3) / sr
audio = np.zeros_like(t)
roar_env = np.exp(-((t - 1.05) ** 2) / 0.18)
audio += roar_env * (0.55*np.sin(2*np.pi*(85+40*np.sin(2*np.pi*7*t))*t)
                     + 0.30*np.sin(2*np.pi*170*t) + 0.18*np.random.RandomState(1).randn(len(t))*roar_env)
for bt in (1.9, 2.25, 2.6):
    audio += 0.7 * np.exp(-((t-bt)**2)/0.004) * np.sin(2*np.pi*62*t)
audio = np.clip(audio, -0.95, 0.95)
wav = os.path.join(BASE, "audio.wav")
import wave
with wave.open(wav, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((audio * 32767).astype(np.int16).tobytes())

video = PREFIX + "-3s.mp4"
cmd = ["ffmpeg", "-y", "-framerate", "9", "-i", os.path.join(graded_dir, "f%03d.png"),
       "-i", wav, "-vf", "minterpolate=fps=24:mi_mode=mci", "-c:v", "libx264",
       "-pix_fmt", "yuv420p", "-crf", "19", "-af", "loudnorm=I=-14:TP=-1.5",
       "-c:a", "aac", "-shortest", video]
print(subprocess.run(cmd, capture_output=True, text=True).stderr[-500:])
probe = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries",
                        "format=duration", "-show_entries", "stream=width,height,r_frame_rate,nb_frames,codec_type",
                        "-of", "json", video], capture_output=True, text=True).stdout
print(probe)

gate = {
    "agente": "Grafica3D1",
    "tecnica": "raymarcher SDF CPU originale, smooth-min organico, ombre morbide, AO, bump noise, rim fresnel, SSS finta, aurora, braci",
    "frame_nativi": len(frames), "fps_nativi": 9, "output": "540x960 24fps minterpolate dichiarato",
    "prima_flat": metrics(before), "dopo_full": metrics(after),
    "benchmark_mechacat": {"saturazione": 0.337, "dettaglio_gradiente": 0.0562, "contrasto": 0.155},
    "motion_medio": round(float(np.mean(diffs)), 3),
    "frame_congelati": int(sum(1 for d in diffs if d < 0.05)),
    "scala_mondo": 1.615, "aion_m": 2.6, "rivale_m": 4.2,
    "invarianti": "Aion sinistra 1 dente oro cravatta oro, rivale destra solo occhio destro anatomico rosso sinistro cicatrice, 1 megalodonte, niente testo",
    "ffprobe": json.loads(probe) if probe.strip() else None,
}
with open(PREFIX + "-gate.json", "w") as f:
    json.dump(gate, f, indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))
