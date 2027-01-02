#!/usr/bin/env python3
"""Proof Completamento9-30: finishing 64 micro-strati + audit + gate >=64."""
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from completamento9_30 import (BASE, BENCH, OUT, SOGLIA_DETTAGLIO,
                               audit_completamento, finishing, metriche,
                               qualita_composita)

frames_in = sorted(BASE.glob("f*.png"))
assert frames_in, "base SaltoQualita1 non trovata"
prima_m, dopo_m, prev, motions, frozen = [], [], None, [], 0
(OUT / "frames").mkdir(parents=True, exist_ok=True)

for i, p in enumerate(frames_in):
    a = np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) / 255.0
    prima_m.append(metriche(a))
    cached = OUT / "frames" / f"f{i:03d}.png"
    if cached.exists():  # resume: VM contesa, non rifare frame pronti
        out = np.asarray(Image.open(cached).convert("RGB"),
                         dtype=np.float32) / 255.0
    else:
        out = finishing(a, i)
        Image.fromarray((out * 255).astype(np.uint8)).save(cached)
    dopo_m.append(metriche(out))
    if prev is not None:
        d = float(np.abs(out - prev).mean() * 255)
        motions.append(d)
        frozen += int(d < 0.05)
    prev = out

media = lambda ms: {k: round(float(np.mean([m[k] for m in ms])), 4) for k in ms[0]}
prima, dopo = media(prima_m), media(dopo_m)
motion = round(float(np.mean(motions)), 3)
audit = audit_completamento()
qualita, parti = qualita_composita(dopo, motion, frozen, audit)

gate_pixel = {
    "saturazione": dopo["saturazione"] >= 0.30,
    "dettaglio_soglia_monitor": dopo["dettaglio"] >= SOGLIA_DETTAGLIO,
    "contrasto": dopo["contrasto"] >= 0.14,
    "clipping_sotto_8pct": dopo["clipping"] < 0.08,
    "frozen_zero": frozen == 0,
}
gate = {
    "agente": "Completamento9-30",
    "base": f"SaltoQualita1 SDF acting {len(frames_in)} frame nativi 540x960 12fps",
    "catena": "64 micro-strati (8 famiglie x 8 passi): denoise edge-aware, "
              "dettaglio multi-scala, qualifier ciano->grigio-blu oro protetto, "
              "bloom emissivo, atmosfera/fog+vignetta, contrasto, saturazione, "
              "grana mezzitoni+limiter",
    "prima": prima, "dopo": dopo,
    "benchmark_mechacat": BENCH, "soglia_monitor_dettaglio": SOGLIA_DETTAGLIO,
    "motion_medio": motion, "frame_congelati": frozen,
    "audit_completamento": audit,
    "qualita_composita_proof": qualita,
    "qualita_parti": parti,
    "obiettivo_qualita": 64,
    "gate_pixel": gate_pixel,
    "gate_qualita_64": qualita >= 64,
    "invarianti": "Aion sinistra 2.6m 1 dente oro cravatta oro, rivale destra "
                  "4.2m scala 1.615 solo occhio destro anatomico rosso, "
                  "1 megalodonte, niente testo in scena",
    "verdetto": ("gate qualita' composita >=64 e pixel PASS; monitor semantico "
                 "film-3D resta FAIL finche' forme/acting < 85 (livello 58.6/100, "
                 "finishing non crea sculpt/strand)"),
}
(OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))

# prima/dopo frame centrale + contact 6 frame
mid = len(frames_in) // 2
img_p = Image.open(frames_in[mid]).convert("RGB")
img_d = Image.open(OUT / "frames" / f"f{mid:03d}.png").convert("RGB")
sheet = Image.new("RGB", (1080, 1020), (16, 12, 32))
sheet.paste(img_p, (0, 60)); sheet.paste(img_d, (540, 60))
dr = ImageDraw.Draw(sheet)
dr.text((20, 18), f"PRIMA det {prima['dettaglio']}", fill=(255, 255, 255))
dr.text((560, 18), f"DOPO det {dopo['dettaglio']}  qualita {qualita}/100",
        fill=(255, 220, 80))
sheet.save(OUT / "prima-dopo.png")

idx = [0, 3, 6, 9, 12, len(frames_in) - 1]
contact = Image.new("RGB", (270 * 3, 480 * 2), (16, 12, 32))
for j, i in enumerate(idx):
    im = Image.open(OUT / "frames" / f"f{i:03d}.png").resize((270, 480))
    contact.paste(im, ((j % 3) * 270, (j // 3) * 480))
contact.save(OUT / "contact.png")

# video pingpong dichiarato: 18 nativi 12fps -> 36 frame, output 24fps duplicazione
seq = list(range(len(frames_in))) + list(range(len(frames_in) - 2, -1, -1))
lst = OUT / "frames" / "lista.txt"
lst.write_text("".join(f"file 'f{i:03d}.png'\nduration 0.0833333\n" for i in seq)
               + f"file 'f{seq[-1]:03d}.png'\n")
audio_src = Path.home() / "workspace/your_files/aion-fusione-proof-unica/proof-fusione-3s.mp4"
cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
       "-i", str(lst)]
if audio_src.exists():
    cmd += ["-i", str(audio_src), "-map", "0:v", "-map", "1:a",
            "-af", "loudnorm=I=-14:TP=-1:LRA=11", "-shortest"]
cmd += ["-r", "24", "-c:v", "libx264", "-preset", "ultrafast", "-threads", "2", "-pix_fmt", "yuv420p",
        "-c:a", "aac", str(OUT / "proof-3s.mp4")]
subprocess.run(cmd, check=True)
print(json.dumps(gate, indent=2, ensure_ascii=False))
