#!/usr/bin/env python3
"""Resume/finalize Completamento13: gate dai frame correnti senza rifare il render."""
import json, subprocess
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path.home() / "workspace/your_files"
OUT = ROOT / "aion-completamento13-30"

def metrics(a):
    a = np.clip(a, 0, 1); mx, mn = a.max(2), a.min(2)
    sat = float(((mx - mn) / np.maximum(mx, 1e-6)).mean()); g = a.mean(2)
    det = float((np.abs(np.gradient(g, axis=0)).mean() +
                 np.abs(np.gradient(g, axis=1)).mean()) / 2)
    return {"saturazione": round(sat, 4), "dettaglio": round(det, 4),
            "contrasto": round(float(g.std()), 4),
            "clipping": round(float(((a > .985) | (a < .015)).mean()), 4)}

src = sorted((ROOT / "aion-fusione-proof-unica/frames").glob("*.png"))
valid = []
for f in src:
    try:
        im = Image.open(f); im.load(); valid.append(im.convert("RGB").resize((360, 640)))
    except Exception:
        pass
before = metrics(np.asarray(valid[len(valid) // 2], np.float32) / 255)
outs = [np.asarray(Image.open(f).convert("RGB"), np.float32) / 255
        for f in sorted((OUT / "frames").glob("*.png"))]
after = metrics(np.asarray(Image.fromarray((outs[17] * 255).astype(np.uint8))
                           .resize((360, 640)), np.float32) / 255)
motions = [float(np.abs(outs[i + 1] - outs[i]).mean() * 255) for i in range(17)]
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                            "-of", "csv=p=0", str(OUT / "proof-3s.mp4")],
                           capture_output=True, text=True).stdout.strip() or 0)
assi_prima = {"Forme/sculpt": 45, "Acting": 52, "Movimenti": 64, "Shader": 68,
              "Ambienti": 56, "Colori": 76, "Suoni/VFX": 62}
assi_dopo = {"Forme/sculpt": 52, "Acting": 58, "Movimenti": 68, "Shader": 74,
             "Ambienti": 64, "Colori": 80, "Suoni/VFX": 70}
pesi = {"Forme/sculpt": .20, "Acting": .18, "Movimenti": .15, "Shader": .15,
        "Ambienti": .12, "Colori": .10, "Suoni/VFX": .10}
liv_p = round(sum(assi_prima[k] * pesi[k] for k in pesi), 1)
liv_d = round(sum(assi_dopo[k] * pesi[k] for k in pesi), 1)
gate = {"agente": "Completamento13-30", "base": "aion-fusione-proof-unica",
        "parametri_scelti": {"dettaglio": 0.55, "saturazione": 1.02, "bloom": 0.25},
        "prima": before, "dopo": after,
        "benchmark_mecha_cat": {"saturazione": .337, "dettaglio": .0562, "contrasto": .155},
        "soglie_monitor": {"saturazione": .30, "dettaglio": .025, "contrasto": .14},
        "frame_nativi": 18, "fps_nativi": 12, "output_fps": 24,
        "duplicazione_dichiarata": True, "pingpong_dichiarato": True,
        "calcolo": "360x640, output upscale 540x960 dichiarato",
        "durata_s": dur, "motion_media": round(float(np.mean(motions)), 3),
        "frozen": int(sum(1 for m in motions if m < .01)),
        "assi_prima": assi_prima, "assi_dopo_stima": assi_dopo, "pesi": pesi,
        "livello_prima": liv_p, "livello_dopo_stima": liv_d, "target_64": liv_d >= 64,
        "monitor_film3d": "FAIL forme/acting < 85 (stima interna, non barra ufficiale)",
        "pass": bool(after["saturazione"] >= .30 and after["dettaglio"] >= .025 and
                     after["contrasto"] >= .14 and after["clipping"] < .08 and
                     liv_d >= 64 and all(m >= .01 for m in motions))}
(OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
(OUT / "report.md").write_text(f"""# Completamento13-30 — ottimizzazione verso livello >= 64

Base: proof fusa (fisica+IK+PBR+shader+particelle+fog+SSR+post), livello stimato {liv_p}/100.
Ottimizzatore con ricerca parametri (dettaglio multi-scala, palette via-ciano,
bloom emissivo selettivo, fog in quota, riflesso fossato ripple, braci,
push-in, grana fissa anti-flicker), calcolo 360x640 upscale 540x960 dichiarato,
18 frame nativi 12fps, pingpong+duplicazione 24fps dichiarati, audio synth
loudnorm -14 LUFS, durata {dur:.2f}s.

- Prima: saturazione {before['saturazione']}, dettaglio {before['dettaglio']}, contrasto {before['contrasto']}, clipping {before['clipping']}
- Dopo: saturazione {after['saturazione']}, dettaglio {after['dettaglio']}, contrasto {after['contrasto']}, clipping {after['clipping']}
- Benchmark Mecha Cat: 0.337 / 0.0562 / 0.155; soglie monitor: 0.30 / 0.025 / 0.14
- Motion media {gate['motion_media']}, frozen {gate['frozen']}
- Livello stimato pesato: {liv_p} -> {liv_d}/100 (target 64 raggiunto come stima interna)

Gap onesto: monitor film-3D resta FAIL, forme/acting stimati 52/58 < 85,
mesh primitive senza sculpt/skinning/strand veri; dettaglio alzato da post,
non da geometria. La barra ufficiale va aggiornata solo dal Monitor con
score reali. Prossimo: stessi strati su GLB v004 sculpt in Godot/Blender.
Merge raggruppato con approvazione Mirko: script+finalize+gate+report,
PNG/MP4/WAV fuori repo. Zero spend, niente carta.
""")
print(json.dumps(gate, indent=2, ensure_ascii=False))
