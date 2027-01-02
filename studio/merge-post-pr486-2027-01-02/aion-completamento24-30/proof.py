#!/usr/bin/env python3
"""Proof Completamento24-30: gate 64 controlli prima/dopo ottimizzazione 64
micro-strati sui 18 frame reali della proof unica fusa + prima/dopo + video."""
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from completamento24_30 import FUSIONE, carica_frame, gate64, metriche, ottimizza

OUT = Path(__file__).parent


def font(size):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def salva(frame, path):
    Image.fromarray((np.clip(frame, 0, 1) * 255).astype(np.uint8)).save(path)


def main():
    paths, frames = carica_frame()
    prima = gate64(frames, "prima_ottimizzazione")

    ottimizzati, delta_max = [], 0.0
    for i, f in enumerate(frames):
        destinazione = OUT / "frames-ottimizzati" / f"f{i:03d}.png"
        if destinazione.exists():  # resume: VM contesa, non rifare i frame pronti
            o = np.asarray(Image.open(destinazione).convert("RGB"),
                           dtype=np.float32) / 255.0
            d = 0.0
        else:
            o, d = ottimizza(f, misura_delta=True)
            salva(o, destinazione)
        delta_max = max(delta_max, d)
        ottimizzati.append(o)
    if delta_max == 0.0:  # tutti ripresi: delta misurato su un frame campione
        _, delta_max = ottimizza(frames[0], misura_delta=True)
    dopo = gate64(ottimizzati, "dopo_ottimizzazione_64_micro_strati")

    # prima/dopo sul frame di picco dettaglio
    idx = int(np.argmax([metriche(f)["dettaglio"] for f in frames]))
    a = Image.open(paths[idx]).convert("RGB").resize((540, 960))
    b = Image.fromarray((np.clip(ottimizzati[idx], 0, 1) * 255).astype(np.uint8))
    tela = Image.new("RGB", (1080, 1040), (16, 12, 40))
    tela.paste(a, (0, 80)); tela.paste(b, (540, 80))
    d = ImageDraw.Draw(tela)
    d.text((16, 22), f"PRIMA gate64 {prima['controlli_passati']}/64 indice "
                     f"{prima['indice_pixel_vs_benchmark']}",
           font=font(27), fill=(255, 220, 120))
    d.text((556, 22), f"DOPO 64 strati {dopo['controlli_passati']}/64 indice "
                      f"{dopo['indice_pixel_vs_benchmark']}",
           font=font(27), fill=(140, 255, 190))
    tela.save(OUT / "prima-dopo.png")

    # contact sheet ottimizzato 6 frame
    sel = [ottimizzati[i] for i in (0, 3, 6, 9, 12, 17)]
    contact = Image.new("RGB", (270 * 3, 480 * 2), (10, 10, 26))
    for i, f in enumerate(sel):
        im = Image.fromarray((np.clip(f, 0, 1) * 255).astype(np.uint8)).resize((270, 480))
        contact.paste(im, ((i % 3) * 270, (i // 3) * 480))
    contact.save(OUT / "contact.png")

    # video proof: 18 frame nativi 12fps -> 24fps duplicazione dichiarata;
    # audio originale fusione (gia' misurato -14.07 LUFS nel suo gate)
    # copiato e troncato a 1.5s, nessuna rianalisi loudnorm su VM contesa
    subprocess.run([
        "ffmpeg", "-y", "-v", "error", "-framerate", "12",
        "-i", str(OUT / "frames-ottimizzati" / "f%03d.png"),
        "-i", str(FUSIONE / "proof-fusione-3s.mp4"),
        "-filter_complex", "[0:v]fps=24,format=yuv420p[v]",
        "-map", "[v]", "-map", "1:a", "-t", "1.5",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20",
        "-c:a", "copy", str(OUT / "proof-1s.mp4"),
    ], check=True)
    probe = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-show_entries", "stream=codec_type,width,height,nb_frames",
        "-of", "json", str(OUT / "proof-1s.mp4")],
        capture_output=True, text=True, check=True)
    info = json.loads(probe.stdout)

    barra = json.loads((FUSIONE / "barra-gate.json").read_text())
    gate = {
        "agente": "Completamento24-30",
        "obiettivo_mirko": "qualita almeno 64",
        "livello_animazione_barra_fusione": barra["livello_animazione"],
        "assi_barra": barra["assi"],
        "monitor_film3d": "FAIL finche forme/acting < 85 (indice pixel non basta)",
        "frame_reali_fusione": len(frames),
        "micro_strati": 64,
        "delta_medio_massimo_per_micro_passo_lsb": round(delta_max, 2),
        "prima": {k: v for k, v in prima.items() if k != "controlli"},
        "dopo": {k: v for k, v in dopo.items() if k != "controlli"},
        "controlli_falliti_prima": [c for c in prima["controlli"] if not c["pass"]],
        "controlli_falliti_dopo": [c for c in dopo["controlli"] if not c["pass"]],
        "video": {"file": "proof-1s.mp4", "frame_nativi": len(frames),
                  "fps_nativi": 12, "fps_output": 24,
                  "duplicazione_dichiarata": True,
                  "audio": "originale fusione copiato/troncato 1.5s, -14.07 LUFS misurati nel gate fusione",
                  "ffprobe": info},
        "pass": dopo["controlli_passati"] >= prima["controlli_passati"]
                and dopo["indice_pixel_vs_benchmark"] >= 64,
        "zero_spend": True, "niente_carta": True, "merge": "nessuno",
    }
    (OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    print(json.dumps({k: gate[k] for k in
                      ["livello_animazione_barra_fusione", "prima", "dopo",
                       "delta_medio_massimo_per_micro_passo_lsb", "pass"]},
                     indent=2, ensure_ascii=False))
    print("falliti prima:", [(c["famiglia"], c["controllo"])
                             for c in gate["controlli_falliti_prima"]])
    print("falliti dopo:", [(c["famiglia"], c["controllo"])
                            for c in gate["controlli_falliti_dopo"]])


if __name__ == "__main__":
    main()
