"""Proof LuciVolumetriche3: plate arena v009 + volume animato, gate misurato."""
import glob, json, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from luci_volumetriche import applica, metriche

BASE = os.path.expanduser("~/workspace/your_files")
OUT = os.path.join(BASE, "aion-luci-volumetriche3")
W, H, FPS, N = 540, 960, 12, 24  # 2s nativi 12fps, output 24 duplicazione dichiarata

frames_src = sorted(glob.glob(os.path.join(BASE, "aion-qualita1-shapekey-dettaglio-v009-frames/f*.png")))
assert len(frames_src) >= 12, frames_src
seq = frames_src + frames_src[-2:0:-1]  # pingpong 22
plates = []
for i in range(N):
    im = Image.open(seq[i % len(seq)]).convert("RGB").resize((W, H), Image.LANCZOS)
    plates.append(np.asarray(im, np.float32) / 255.0)

os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
prima_m, dopo_m, motions, lums = [], [], [], []
prev = None
for i, plate in enumerate(plates):
    t = i / FPS
    out = applica(plate, t)
    Image.fromarray((out * 255).astype(np.uint8)).save(os.path.join(OUT, "frames", f"f{i:03d}.png"))
    prima_m.append(metriche(plate)); dopo_m.append(metriche(out))
    lums.append(float(out.mean()))
    if prev is not None:
        motions.append(float(np.abs(out - prev).mean()) * 255)
    prev = out
    if i == 14:
        Image.fromarray((plate * 255).astype(np.uint8)).save(os.path.join(OUT, "_prima.png"))
        Image.fromarray((out * 255).astype(np.uint8)).save(os.path.join(OUT, "_dopo.png"))

def media(ms, k): return round(float(np.mean([m[k] for m in ms])), 4)
prima = {k: media(prima_m, k) for k in prima_m[0]}
dopo = {k: media(dopo_m, k) for k in dopo_m[0]}
frozen = int(sum(1 for m in motions if m < 0.05))
flash = int(sum(1 for a, b in zip(lums, lums[1:]) if abs(b - a) > 0.10))

# audio synth: rombo vulcano + whoosh sul beat, poi loudnorm -14 LUFS
sr, dur = 44100, N / FPS
tt = np.arange(int(sr * dur)) / sr
rng = np.random.default_rng(7)
noise = np.cumsum(rng.normal(0, 1, len(tt))); noise /= np.abs(noise).max()
audio = 0.35 * np.sin(2 * np.pi * 52 * tt) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.4 * tt))
audio += 0.22 * noise
for beat in (0.55, 2.05):
    audio += 0.5 * np.exp(-((tt - beat) ** 2) / 0.02) * np.sin(2 * np.pi * 90 * tt)
audio = audio / np.abs(audio).max() * 0.85
with wave.open(os.path.join(OUT, "_audio.wav"), "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
    wf.writeframes((audio * 32767).astype(np.int16).tobytes())

subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
                "-i", os.path.join(OUT, "frames/f%03d.png"), "-i", os.path.join(OUT, "_audio.wav"),
                "-vf", "fps=24", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-shortest",
                os.path.join(OUT, "proof-luci-volumetriche-2s.mp4")], check=True)

# prima/dopo affiancati con etichette
p = Image.open(os.path.join(OUT, "_prima.png")).resize((360, 640))
d = Image.open(os.path.join(OUT, "_dopo.png")).resize((360, 640))
sheet = Image.new("RGB", (728, 676), (16, 10, 32))
sheet.paste(p, (0, 36)); sheet.paste(d, (368, 36))
dr = ImageDraw.Draw(sheet)
dr.text((8, 10), "PRIMA plate v009", fill=(255, 220, 120))
dr.text((376, 10), "DOPO luci volumetriche 64 strati", fill=(255, 220, 120))
sheet.save(os.path.join(OUT, "prima-dopo.png"))

# contact 6 beat
idx = [0, 5, 10, 14, 19, 23]
cells = [Image.open(os.path.join(OUT, "frames", f"f{i:03d}.png")).resize((180, 320)) for i in idx]
contact = Image.new("RGB", (180 * 6 + 50, 320), (16, 10, 32))
for j, c in enumerate(cells):
    contact.paste(c, (j * 190, 0))
contact.save(os.path.join(OUT, "contact.png"))

BENCH = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
SOGLIA = {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14}
gate = {
    "prima": prima, "dopo": dopo, "benchmark_mecha_cat": BENCH, "soglia_monitor": SOGLIA,
    "pass_pixel": {k: bool(dopo[k] >= SOGLIA[k]) for k in SOGLIA},
    "frame_nativi": N, "fps_nativi": FPS, "output": "540x960 24fps duplicazione dichiarata",
    "upscale_plate": "216x384 -> 540x960 lanczos dichiarato",
    "motion_medio": round(float(np.mean(motions)), 3), "frozen": frozen,
    "flash_sopra_soglia": flash, "strati_integrazione": 64,
    "froxel": "griglia 1/3 res 180x320 ricomposta pieno frame, campi cache",
    "audio": "synth originale loudnorm -14 LUFS",
}
gate["gate_pixel_pass"] = all(gate["pass_pixel"].values()) and frozen == 0
json.dump(gate, open(os.path.join(OUT, "gate.json"), "w"), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))
