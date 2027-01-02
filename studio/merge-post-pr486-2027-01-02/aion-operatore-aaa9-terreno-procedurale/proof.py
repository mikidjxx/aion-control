"""Proof OperatoreAAA9: terreno procedurale AAA in AION, gate misurato."""
import json
import math
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terreno_procedurale_aaa as tp

QUI = os.path.dirname(os.path.abspath(__file__))
BENCH = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
SOGLIE = {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14}


def main():
    lin, h_grezza = tp.genera_heightfield()
    lin2, h_grezza2 = tp.genera_heightfield()
    deterministico = tp.hash_terreno(h_grezza) == tp.hash_terreno(h_grezza2)
    h, sedimento, pend_prima, pend_dopo = tp.erosione_termica(h_grezza)
    pesi, nomi, pendenza = tp.splatmap(lin, h)
    punti = tp.scatter(lin, h, pendenza)
    lod = tp.lod_stats(h)
    tris_obj = tp.export_obj(os.path.join(QUI, "terreno-aaa.obj"), lin, h)

    ricetta = {"seed": tp.SEED, "extent_m": tp.EXTENT, "vertici_lato": tp.N,
               "arena_diametro_m": 42, "piattaforma_r_m": 13,
               "fossato_r_m": [13, 17], "erosione_iterazioni": 60,
               "hash_heightfield": tp.hash_terreno(h)}
    with open(os.path.join(QUI, "ricetta.json"), "w") as f:
        json.dump(ricetta, f, indent=2)

    # prima: heightfield grezza, shading piatto senza erosione/splat/scatter
    h_prima = h_grezza
    img_prima = tp.render(lin, h_prima, pesi, [], t=0.5, prima=True)
    img_dopo = tp.render(lin, h, pesi, punti, t=0.5, prima=False)

    pd = Image.new("RGB", (1080, 1000), (12, 10, 30))
    pd.paste(img_prima, (0, 40))
    pd.paste(img_dopo, (540, 40))
    d = ImageDraw.Draw(pd)
    d.text((18, 12), "PRIMA terreno piatto", fill=(255, 255, 255))
    d.text((558, 12), "DOPO procedurale AAA9", fill=(255, 220, 120))
    pd.save(os.path.join(QUI, "prima-dopo.png"))

    # video 2s: 12 frame nativi 12fps -> 24fps duplicazione dichiarata
    frames = []
    plate = tp.render(lin, h, pesi, punti, t=0.5, personaggi=False)
    with tempfile.TemporaryDirectory() as tmp:
        for i in range(24):
            t = i / 24.0
            img = tp.frame_su_plate(plate, t)
            frames.append(np.asarray(img).astype(np.float64))
            img.save(os.path.join(tmp, f"f{i:03d}.png"))
        # audio synth: rombo vulcano + vento, loudnorm -14 LUFS
        sr = 48000
        tt = np.arange(sr * 2) / sr
        rng = np.random.default_rng(3)
        rumore = np.cumsum(rng.normal(0, 1, len(tt)))
        rumore = rumore / np.abs(rumore).max()
        audio = (0.55 * np.sin(2 * np.pi * 42 * tt)
                 * (0.7 + 0.3 * np.sin(2 * np.pi * 0.5 * tt))
                 + 0.35 * rumore * (0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * tt + 1)))
        audio = np.tanh(audio / np.abs(audio).max() * 2.2)
        audio = (audio / np.abs(audio).max() * 0.85 * 32767).astype(np.int16)
        wav = os.path.join(tmp, "audio.wav")
        import wave
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(sr)
            w.writeframes(audio.tobytes())
        out = os.path.join(QUI, "proof-2s.mp4")
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", "12", "-i", os.path.join(tmp, "f%03d.png"),
             "-i", wav, "-vf", "fps=24", "-af", "loudnorm=I=-14.0:TP=-1.5:LRA=11",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
             "-c:a", "aac", "-shortest", out],
            check=True, capture_output=True)

    # contact sheet 4 frame
    contact = Image.new("RGB", (1080, 480), (12, 10, 30))
    for i, idx in enumerate((0, 8, 16, 23)):
        contact.paste(Image.fromarray(frames[idx].astype(np.uint8))
                      .resize((270, 480)), (i * 270, 0))
    contact.save(os.path.join(QUI, "contact.png"))

    diffs = [np.abs(frames[i + 1] - frames[i]).mean() for i in range(len(frames) - 1)]
    frozen = int(sum(1 for v in diffs if v < 0.05))
    motion = float(np.mean(diffs))

    # loudness misurata sul file finale
    r = subprocess.run(["ffmpeg", "-i", os.path.join(QUI, "proof-2s.mp4"),
                        "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    lufs = float(m[-1]) if m else None
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", os.path.join(QUI, "proof-2s.mp4")],
        capture_output=True, text=True)
    durata = float(probe.stdout.strip())

    met_prima = tp.metriche(img_prima)
    met_dopo = tp.metriche(img_dopo)
    splat_pct = {nomi[i]: round(float(pesi[..., i].mean()) * 100, 2)
                 for i in range(len(nomi))}
    gate_pixel = all(met_dopo[k] >= SOGLIE[k] for k in SOGLIE)
    gate = {
        "operatore": "AAA9 terreno procedurale",
        "deterministico_hash_uguale": deterministico,
        "hash_heightfield": tp.hash_terreno(h),
        "vertici": int(tp.N * tp.N), "triangoli_hero": tris_obj,
        "erosione": {"iterazioni": 60, "sedimento_m3": round(sedimento, 1),
                     "pendenza_max_prima": round(pend_prima, 3),
                     "pendenza_max_dopo": round(pend_dopo, 3)},
        "splatmap_pct": splat_pct,
        "splatmap_somma_pct": round(sum(splat_pct.values()), 2),
        "scatter_istanze": len(punti),
        "lod": lod,
        "pixel_prima": met_prima, "pixel_dopo": met_dopo,
        "soglie_monitor": SOGLIE, "benchmark_mecha_cat": BENCH,
        "gate_pixel_pass": gate_pixel,
        "video": {"durata_s": round(durata, 2), "frame_nativi": 24,
                  "fps_nativi": 12, "fps_output": 24,
                  "duplicazione_dichiarata": True, "frozen": frozen,
                  "motion_medio": round(motion, 3), "lufs_misurati": lufs},
        "invarianti": {"aion_sx_m": 2.6, "rivale_dx_m": 4.2,
                       "scala": round(4.2 / 2.6, 3), "dente_oro": 1,
                       "occhio_rosso": "destro anatomico rivale",
                       "megalodonti": 1, "testo_in_scena": False},
        "monitor_film3d": "FAIL",
        "zero_spend": True, "carta": False, "merge": False,
    }
    with open(os.path.join(QUI, "gate.json"), "w") as f:
        json.dump(gate, f, indent=2)
    print(json.dumps(gate, indent=2))


if __name__ == "__main__":
    main()
