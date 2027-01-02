import json, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw
from emissive_maps import scena_base_e_maschere, applica_emissive, metriche, MAPPE, W, H

BENCH = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
SOGLIE = {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14}

# frame picco: emissive OFF (solo base) vs ON
base, maschere = scena_base_e_maschere(t=0.9)
off = (np.clip(base * 0.92, 0, 1) * 255).astype(np.uint8)
on = applica_emissive(base, maschere, t=0.9)
m_off, m_on = metriche(off), metriche(on)

# prima/dopo
pd = Image.new("RGB", (W * 2, H))
pd.paste(Image.fromarray(off), (0, 0)); pd.paste(Image.fromarray(on), (W, 0))
pd.save("prima-dopo.png")

# sheet mappe emissive (4 canali colorati)
sheet = Image.new("RGB", (W * 2, H // 2))
for i, (nome, (colore, inten, _)) in enumerate(MAPPE.items()):
    m = maschere[nome][..., None] * np.array(colore)[None, None] * min(inten, 1.6)
    tile = Image.fromarray((np.clip(m, 0, 1) * 255).astype(np.uint8)).resize((W // 2, H // 2))
    sheet.paste(tile, ((i % 4) * (W // 2), 0))
sheet.save("mappe-emissive.png")

# video 24 frame nativi 12fps = 2s, output 24fps duplicazione dichiarata
frames = []
for i in range(24):
    t = i / 12.0
    b, m = scena_base_e_maschere(t=t)
    frames.append(applica_emissive(b, m, t=t))
for i, f in enumerate(frames):
    Image.fromarray(f).save(f"/tmp/em1_{i:02d}.png")
contact = Image.new("RGB", (W // 2 * 4, H // 2))
for i, idx in enumerate([0, 8, 16, 23]):
    contact.paste(Image.fromarray(frames[idx]).resize((W // 2, H // 2)), (i * W // 2, 0))
contact.save("contact.png")
motion = float(np.mean([np.abs(frames[i].astype(float) - frames[i-1].astype(float)).mean()
                        for i in range(1, len(frames))]))
frozen = int(sum(1 for i in range(1, len(frames))
                 if np.abs(frames[i].astype(float) - frames[i-1].astype(float)).mean() < 0.01))

# audio synth: rumble lava + thump picco, loudnorm dopo in ffmpeg
sr = 44100; tt = np.arange(sr * 2) / sr
rng = np.random.default_rng(7)
audio = 0.10 * np.sin(2 * np.pi * 48 * tt) + 0.05 * rng.standard_normal(len(tt))
audio = np.convolve(audio, np.ones(400) / 400, mode="same") * 6
thump = np.exp(-((tt - 0.9) ** 2) / 0.004) * np.sin(2 * np.pi * 62 * tt) * 0.7
audio = np.clip(audio + thump, -1, 1)
with wave.open("/tmp/em1.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((audio * 32767).astype(np.int16).tobytes())
subprocess.run(["ffmpeg", "-y", "-framerate", "12", "-i", "/tmp/em1_%02d.png",
                "-i", "/tmp/em1.wav", "-vf", "fps=24", "-c:v", "libx264",
                "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5",
                "-c:a", "aac", "-shortest", "proof-2s.mp4"],
               check=True, capture_output=True)
probe = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries",
                        "format=duration", "-of", "csv=p=0", "proof-2s.mp4"],
                       capture_output=True, text=True).stdout.strip()

gate_pixel = all(m_on[k] >= SOGLIE[k] for k in SOGLIE)
gate = {
    "agente": "EmissiveMaps1", "benchmark_mecha_cat": BENCH, "soglie_monitor": SOGLIE,
    "prima_emissive_off": m_off, "dopo_emissive_on": m_on,
    "gate_pixel_pass": gate_pixel,
    "mappe": {k: {"colore_hdr": v[0], "intensita": v[1], "animazione": v[2],
                  "copertura_pct": round(float((maschere[k] > 0.05).mean() * 100), 2)}
              for k, v in MAPPE.items()},
    "video": {"frame_nativi": 24, "fps_nativi": 12, "output_fps": 24,
              "duplicazione_dichiarata": True, "durata_s": probe,
              "motion": round(motion, 3), "frozen": frozen},
    "invarianti": {"aion_sinistra_m": 2.6, "rivale_destra_m": 4.2, "scala": 1.615,
                   "dente_oro": 1, "occhio_rosso": "solo destro anatomico",
                   "megalodonte": 1, "testo_in_scena": False},
    "monitor_film3d": "FAIL (forme/acting <85, proof stilizzata)",
    "zero_spend": True, "merge": False,
}
json.dump(gate, open("gate.json", "w"), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))
