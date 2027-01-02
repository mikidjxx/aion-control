#!/usr/bin/env python3
import json, subprocess, wave
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
import shader_ambienti1 as sa

OUT = Path(__file__).parent
BENCH = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
SOGLIE = {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14}

before = (sa.render(0.8, full=False) * 255).astype(np.uint8)
frames, mets = [], []
for i in range(24):  # 12 fps nativi, 2.0 s
    fr = (sa.render(i / 12.0, full=True) * 255).astype(np.uint8)
    frames.append(fr); mets.append(sa.metrics(fr))
after = frames[12]
mb, ma = sa.metrics(before), {k: round(float(np.mean([m[k] for m in mets])), 4)
                              for k in BENCH}
motion = float(np.mean([np.abs(frames[i+1].astype(float) - frames[i]).mean()
                        for i in range(len(frames) - 1)]))
frozen = int(sum(1 for i in range(len(frames) - 1)
                 if np.abs(frames[i+1].astype(float) - frames[i]).mean() < 0.05))

# prima/dopo con etichette fuori dai frame
sheet = Image.new("RGB", (sa.W * 2 + 12, sa.H + 44), (18, 10, 32))
sheet.paste(Image.fromarray(before), (0, 44))
sheet.paste(Image.fromarray(after), (sa.W + 12, 44))
d = ImageDraw.Draw(sheet)
d.text((14, 14), "PRIMA plate piatta", fill=(255, 220, 120))
d.text((sa.W + 26, 14), "DOPO shader ambientazioni (9 strati)", fill=(120, 255, 210))
sheet.save(OUT / "prima-dopo.png")
contact = Image.new("RGB", (270 * 4, 480), (0, 0, 0))
for j, idx in enumerate([0, 8, 16, 23]):
    contact.paste(Image.fromarray(frames[idx]).resize((270, 480)), (j * 270, 0))
contact.save(OUT / "contact.png")
(OUT / "ambiente.glsl").write_text(sa.GLSL)
(OUT / "ambiente.wgsl").write_text(sa.WGSL)

# audio synth: vento + rombo vulcano + bolle fossato, normalizzato
sr, dur = 48000, 2.0
tt = np.arange(int(sr * dur)) / sr
rng = np.random.default_rng(3)
wind = np.convolve(rng.standard_normal(len(tt)), np.ones(240) / 240, "same")
audio = 0.5 * wind * (0.6 + 0.4 * np.sin(2 * np.pi * 0.4 * tt)) \
    + 0.35 * np.sin(2 * np.pi * 48 * tt) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.8 * tt)) \
    + 0.12 * np.sin(2 * np.pi * (300 + 120 * np.sin(2 * np.pi * 1.7 * tt)) * tt)
audio *= np.minimum(1, np.minimum(tt, dur - tt) * 8)
audio = audio / np.max(np.abs(audio)) * 0.72
with wave.open(str(OUT / "_audio.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((audio * 32767).astype(np.int16).tobytes())

raw = b"".join(f.tobytes() for f in frames)
cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
       "-s", f"{sa.W}x{sa.H}", "-r", "12", "-i", "-",
       "-i", str(OUT / "_audio.wav"),
       "-vf", "fps=24", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
       "-c:a", "aac", "-shortest", str(OUT / "proof-2s.mp4")]
subprocess.run(cmd, input=raw, check=True)
probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration", "-of", "csv=p=0",
                        str(OUT / "proof-2s.mp4")],
                       capture_output=True, text=True).stdout.strip()
loud = subprocess.run(["ffmpeg", "-i", str(OUT / "proof-2s.mp4"), "-af",
                       "loudnorm=print_format=json", "-f", "null", "-"],
                      capture_output=True, text=True).stderr
lufs = None
try:
    lufs = round(float(json.loads(loud[loud.rindex("{"):loud.rindex("}") + 1])
                       ["input_i"]), 2)
except Exception:
    pass
(OUT / "_audio.wav").unlink()

gate = {
    "agente": "ShaderAmbienti1", "benchmark_mecha_cat": BENCH, "soglie_monitor": SOGLIE,
    "prima": mb, "dopo_media_24_frame": ma,
    "pass_pixel": {k: bool(ma[k] >= SOGLIE[k]) for k in BENCH},
    "frame_nativi": "24 @12fps, output 24fps duplicazione dichiarata",
    "durata_s": float(probe), "motion_medio": round(motion, 3),
    "congelati": frozen, "audio_lufs_misurati": lufs,
    "invarianti": "arena vulcano, fossato turchese, esattamente 1 megalodonte (pinna), "
                  "pubblico, lava, niente testo nei frame, personaggi assenti di proposito "
                  "(plate ambiente per compositing)",
    "monitor_film3d": "FAIL finche forme/acting <85: shader ambiente non crea sculpt/acting",
}
gate["gate_pixel_pass"] = all(gate["pass_pixel"].values()) and frozen == 0
(OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
print(json.dumps(gate, indent=2, ensure_ascii=False))
