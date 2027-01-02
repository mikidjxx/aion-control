"""Proof EmissiveMaps3: mappe + applicazione animata su plate v009, gate."""
import json, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emissive_maps3 import genera_mappe, applica_emissive, REGISTRO

BASE = os.path.expanduser("~/workspace/your_files")
OUT = os.path.join(BASE, "aion-emissive-maps3")
FRAMES = os.path.join(BASE, "aion-qualita1-shapekey-dettaglio-v009-frames")

mappe = genera_mappe()
for nome, m in mappe.items():
    Image.fromarray((m * 255).astype(np.uint8)).save(
        os.path.join(OUT, "maps", nome + ".png"))

src = sorted(os.listdir(FRAMES))[:12]
seq = src + src[::-1]                      # pingpong dichiarato: 24 frame
FPS = 12
frames_out, emissive_mid, maschere_mid = [], None, None
for i, fn in enumerate(seq):
    img = np.asarray(Image.open(os.path.join(FRAMES, fn)).convert("RGB"),
                     np.float32) / 255
    t = i / FPS
    picco = float(np.exp(-((t - 1.0) ** 2) / 0.08))   # beat al centro
    out, em, masch = applica_emissive(img, mappe, t=t, picco=picco)
    frames_out.append(out)
    if i == 12:
        emissive_mid, maschere_mid, prima_mid, dopo_mid = em, masch, img, out

os.makedirs(os.path.join(OUT, "frames"), exist_ok=True)
for i, f in enumerate(frames_out):
    Image.fromarray((f * 255).astype(np.uint8)).resize(
        (540, 960), Image.LANCZOS).save(os.path.join(OUT, "frames", f"f{i:03d}.png"))

# Audio synth: rumble lava + swell sul picco, loudnorm -14 LUFS via ffmpeg
sr = 48000; dur = len(frames_out) / FPS
tt = np.arange(int(sr * dur)) / sr
rng = np.random.default_rng(7)
noise = np.convolve(rng.standard_normal(len(tt)), np.ones(400) / 400, "same")
swell = np.exp(-((tt - 1.0) ** 2) / 0.10)
audio = 0.5 * noise * (0.6 + 0.8 * swell) + 0.25 * np.sin(2 * np.pi * (55 + 40 * swell) * tt) * swell
audio = (audio / np.abs(audio).max() * 0.8 * 32767).astype(np.int16)
import wave
with wave.open(os.path.join(OUT, "audio.wav"), "w") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
    wf.writeframes(audio.tobytes())

subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
                "-i", os.path.join(OUT, "frames", "f%03d.png"),
                "-i", os.path.join(OUT, "audio.wav"),
                "-r", "24", "-c:v", "libx264", "-preset", "ultrafast", "-threads", "2", "-pix_fmt", "yuv420p",
                "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-shortest",
                os.path.join(OUT, "proof-2s.mp4")], check=True)

def metriche(img):
    mx, mn = img.max(2), img.min(2)
    sat = float(np.mean(np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0)))
    gray = img.mean(2)
    det = float(np.mean(np.abs(np.gradient(gray, axis=1))) +
                np.mean(np.abs(np.gradient(gray, axis=0))))
    con = float(gray.std())
    clip = float(np.mean(img > 0.985))
    return dict(saturazione=round(sat, 4), dettaglio=round(det, 4),
                contrasto=round(con, 4), clipping=round(clip, 4))

mp, md = metriche(prima_mid), metriche(dopo_mid)
motion = float(np.mean([np.abs(frames_out[i+1] - frames_out[i]).mean()
                        for i in range(len(frames_out) - 1)]))
frozen = int(sum(1 for i in range(len(frames_out) - 1)
                 if np.abs(frames_out[i+1] - frames_out[i]).mean() < 1e-4))
copertura = {k: round(float(np.mean(v > 0.25)), 4) for k, v in maschere_mid.items()}
bench = dict(saturazione=0.337, dettaglio=0.0562, contrasto=0.155)
soglie = dict(saturazione=0.30, dettaglio=0.025, contrasto=0.14)
gate_pixel = all(md[k] >= soglie[k] for k in soglie)
gate = dict(
    prima=mp, dopo=md, benchmark_mecha_cat=bench, soglie_monitor=soglie,
    gate_pixel="PASS" if gate_pixel else "FAIL",
    dettaglio_pct_benchmark=round(md["dettaglio"] / bench["dettaglio"] * 100, 1),
    copertura_maschere=copertura,
    emissive_hdr_max=round(float(emissive_mid.max()), 2),
    emissive_hdr_media=round(float(emissive_mid.mean()), 4),
    frame_nativi=len(frames_out), fps_nativi=FPS,
    output="540x960 24fps duplicazione dichiarata, pingpong sorgente dichiarato",
    motion=round(motion, 5), frozen=frozen,
    registro={k: dict(colore=v["colore"], intensita=v["intensita"],
                      pulse_hz=v["pulse_hz"], mappa=v["mappa"])
              for k, v in REGISTRO.items()},
    monitor_film3d="FAIL (emissive su plate mesh primitive, forme/acting <85)",
)
json.dump(gate, open(os.path.join(OUT, "gate.json"), "w"), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))

# Prima/dopo + strip mappe emissive
W, H = 360, 640
sheet = Image.new("RGB", (W * 2, H + 190), (16, 12, 28))
sheet.paste(Image.fromarray((prima_mid * 255).astype(np.uint8)), (0, 0))
sheet.paste(Image.fromarray((dopo_mid * 255).astype(np.uint8)), (W, 0))
em_vis = np.clip(emissive_mid / 3.0, 0, 1)
sheet.paste(Image.fromarray((em_vis * 255).astype(np.uint8)).resize((180, 190)),
            (0, H))
x = 180
for nome in ["lava_cracks", "gold_sparkle", "water_caustic", "iris_radial"]:
    sheet.paste(Image.fromarray((mappe[nome] * 255).astype(np.uint8))
                .convert("RGB").resize((135, 190)), (x, H)); x += 135
d = ImageDraw.Draw(sheet)
d.text((8, 8), "PRIMA plate v009", fill=(255, 255, 120))
d.text((W + 8, 8), "DOPO emissive+bloom", fill=(255, 255, 120))
d.text((8, H + 6), "emissive HDR", fill=(255, 180, 80))
for i, lab in enumerate(["lava", "oro", "acqua", "iride"]):
    d.text((188 + i * 135, H + 6), lab, fill=(255, 180, 80))
sheet.save(os.path.join(OUT, "prima-dopo.png"))

# Contact 6 beat
contact = Image.new("RGB", (180 * 6, 320), (16, 12, 28))
for j, idx in enumerate([0, 5, 9, 12, 16, 23]):
    contact.paste(Image.fromarray((frames_out[idx] * 255).astype(np.uint8))
                  .resize((180, 320)), (j * 180, 0))
contact.save(os.path.join(OUT, "contact.png"))
print("OK")
