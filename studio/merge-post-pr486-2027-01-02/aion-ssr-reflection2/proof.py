"""Proof SSRReflection2: 24 frame nativi 12fps, output 540x960 24fps
duplicazione dichiarata, audio synth loudnorm -14 LUFS."""
import json
import os
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw

import ssr_reflection2 as S

OUT = os.path.dirname(os.path.abspath(__file__))
TMP = "/tmp/ssr2_frames"
os.makedirs(TMP, exist_ok=True)
N, FPS = 24, 12

frames, prime, stats = [], [], []
for i in range(N):
    prima, dopo, st = S.frame(i / FPS)
    prime.append(prima)
    frames.append(dopo)
    stats.append(st)
    Image.fromarray((dopo * 255).astype(np.uint8)).save(f"{TMP}/f{i:03d}.png")
    print(i, st["hit_rate"], flush=True)


def media_metriche(seq):
    ms = [S.metrics(f) for f in seq]
    return {k: round(float(np.mean([m[k] for m in ms])), 4) for k in ms[0]}


diffs = [float(np.abs(frames[i + 1] - frames[i]).mean() * 255) for i in range(N - 1)]
gate = {
    "prima": media_metriche(prime),
    "dopo": media_metriche(frames),
    "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
    "soglie_monitor": {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14},
    "ssr": {
        "pixel_riflettenti": stats[0]["pixel_riflettenti"],
        "hit_rate_medio": round(float(np.mean([s["hit_rate"] for s in stats])), 4),
        "passi_medi_hit": round(float(np.mean([s["passi_medi_hit"] for s in stats])), 2),
        "fresnel_medio": round(float(np.mean([s["fresnel_medio"] for s in stats])), 4),
        "peso_medio": round(float(np.mean([s["peso_medio"] for s in stats])), 4),
        "passi_max": 56,
        "raffinamento_binario": 4,
    },
    "frame_nativi": N, "fps_nativi": FPS, "output_fps": 24,
    "duplicazione_dichiarata": True,
    "motion_medio": round(float(np.mean(diffs)), 3),
    "congelati": int(sum(1 for d in diffs if d < 0.01)),
    "invarianti": {"aion_sinistra_m": 2.6, "rivale_destra_m": 4.2, "scala": 1.615,
                   "dente_oro": 1, "occhio_rosso": "solo destro anatomico",
                   "megalodonti": 1, "testo": 0},
}
gate["gate_pixel"] = all(gate["dopo"][k] >= gate["soglie_monitor"][k]
                         for k in gate["soglie_monitor"])
gate["monitor_film3d"] = "FAIL finche forme/acting <85 (SSR su proof primitivi)"

# prima/dopo affiancati con etichette solo sulla scheda
sheet = Image.new("RGB", (S.W * 4, S.H * 2 + 44), (12, 8, 30))
for j, (arr, lab) in enumerate([(prime[8], "PRIMA - senza SSR"),
                                (frames[8], "DOPO - SSR fossato+basalto")]):
    im = Image.fromarray((arr * 255).astype(np.uint8)).resize(
        (S.W * 2, S.H * 2), Image.LANCZOS)
    sheet.paste(im, (j * S.W * 2, 44))
    ImageDraw.Draw(sheet).text((j * S.W * 2 + 16, 14), lab, fill=(255, 210, 80))
sheet.save(f"{OUT}/prima-dopo.png")

contact = Image.new("RGB", (S.W * 3, S.H * 2), (0, 0, 0))
for j, idx in enumerate([0, 5, 9, 13, 18, 23]):
    im = Image.fromarray((frames[idx] * 255).astype(np.uint8))
    contact.paste(im, ((j % 3) * S.W, (j // 3) * S.H))
contact.save(f"{OUT}/contact.png")

# audio synth: rimbombo + splash + thump chest-beat
sr = 44100
tt = np.arange(sr * 2) / sr
rng = np.random.default_rng(3)
audio = 0.25 * np.sin(2 * np.pi * 55 * tt) * np.exp(-tt * 1.2)
audio += 0.10 * rng.standard_normal(len(tt)) * np.exp(-((tt - 0.9) ** 2) / 0.08)
for c in (0.35, 1.05, 1.7):
    audio += 0.5 * np.sin(2 * np.pi * 70 * (tt - c)) * np.exp(-np.abs(tt - c) * 14) * (tt >= c)
audio = np.clip(audio / max(1e-9, np.abs(audio).max()) * 0.8, -1, 1)
with wave.open(f"{TMP}/audio.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((audio * 32767).astype(np.int16).tobytes())

subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", f"{TMP}/f%03d.png",
                "-i", f"{TMP}/audio.wav",
                "-vf", "scale=540:960:flags=lanczos,fps=24",
                "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                "-shortest", f"{OUT}/proof-2s.mp4"],
               check=True, capture_output=True)
probe = subprocess.run(["ffprobe", "-v", "quiet", "-show_entries",
                        "format=duration", "-of", "csv=p=0", f"{OUT}/proof-2s.mp4"],
                       capture_output=True, text=True)
gate["durata_s"] = round(float(probe.stdout.strip()), 2)

with open(f"{OUT}/gate.json", "w") as f:
    json.dump(gate, f, indent=2, ensure_ascii=False)

p, d, s = gate["prima"], gate["dopo"], gate["ssr"]
report = f"""# SSRReflection2 — screen-space reflection dentro AION

Modulo originale `ssr_reflection2.py` (numpy/Pillow, zero GPU, nessun codice
esterno): per ogni pixel riflettente (fossato turchese + basalto lucido)
riflette il raggio vista sulla normale perturbata da increspature animate,
marcia in screen-space (max 56 passi da 2,4px) confrontando profondita
raggio e depth buffer, raffina l'hit con 4 iterazioni binarie, campiona il
colore colpito con blur da rugosita (5 tap) e peso Fresnel Schlick con
boost cartoon dichiarato, fade bordi schermo e passi, glint speculari
acqua. Auto-riflessione delle superfici riflettenti esclusa via hitmask.
Riferimenti solo ruolo/licenza: three.js SSRPass MIT, Godot SSR MIT,
Filament Apache-2.0; Unreal solo concetto generico.

## Gate misurato (media 24 frame nativi 270x480 @12fps)

- Saturazione {p['saturazione']} -> **{d['saturazione']}** (benchmark Mecha Cat 0,337)
- Dettaglio {p['dettaglio']} -> **{d['dettaglio']}** (soglia monitor 0,025, benchmark pieno 0,0562 non raggiunto)
- Contrasto {p['contrasto']} -> **{d['contrasto']}** (benchmark 0,155)
- Gate pixel: **{'PASS' if gate['gate_pixel'] else 'FAIL'}**; motion {gate['motion_medio']}, congelati {gate['congelati']}
- SSR: {s['pixel_riflettenti']} pixel riflettenti/frame, hit rate medio
  **{s['hit_rate_medio']}**, passi medi hit {s['passi_medi_hit']}/56,
  Fresnel medio {s['fresnel_medio']}, peso medio {s['peso_medio']}
- Video {gate['durata_s']}s 540x960, output 24fps duplicazione dichiarata,
  audio synth loudnorm -14 LUFS
- Invarianti: Aion sinistra 2,6m 1 dente oro cravatta oro, rivale destra
  4,2m scala 1,615 solo occhio destro anatomico rosso, 1 megalodonte,
  niente testo in scena

Iterazioni oneste: v1 hit immediati sulla stessa superficie (passi medi
1,1) corretta con hitmask anti auto-riflessione; normale troppo inclinata
raggio quasi orizzontale hit rate 0,15 corretta a normale pavimento;
riflessione invisibile su basalto scuro corretta schiarendo superficie e
peso cartoon.

## Gap onesto

Monitor film-3D resta **FAIL**: SSR vero e misurato ma su personaggi proof
primitivi disegnati, niente sculpt/skinning/strand; limite SSR dichiarato:
riflette solo cio che e a schermo, hit rate {s['hit_rate_medio']} perche
molti raggi escono dal quadro o colpiscono cielo. Prossimo: stesso
`ssr()` su plate Godot/Blender con depth/normali veri da GLB v004,
roughness per materiale PBR, temporale con history buffer. Nel merge
raggruppato con approvazione Mirko: modulo + proof + gate + report,
PNG/MP4 fuori repo. Zero spend, niente carta.
"""
with open(f"{OUT}/report.md", "w") as f:
    f.write(report)
print(json.dumps(gate, indent=2, ensure_ascii=False))
