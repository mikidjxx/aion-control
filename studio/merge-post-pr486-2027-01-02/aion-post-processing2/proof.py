#!/usr/bin/env python3
"""Proof PostProcessing2: applica i 64 micro-strati al frame arena v009."""
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from post_processing2 import Parametri, applica_post, gate, metriche

QUI = Path(__file__).parent
BASE = QUI.parent / "aion-qualita1-shapekey-dettaglio-v009-prima.png"


def main() -> None:
    base = np.asarray(Image.open(BASE).convert("RGB"))
    prima = metriche(base.astype(np.float32) / 255.0)
    r = applica_post(base, Parametri())
    dopo = metriche(r.immagine)
    det_pre_grana = metriche(r.pre_grana)["dettaglio"]
    g = gate(prima, dopo, det_pre_grana)
    g.update({
        "strati_applicati": r.strati_applicati,
        "famiglie": r.famiglie,
        "delta_max_passo_lsb": round(r.delta_max_passo_lsb, 3),
        "hash_parametri": r.hash_parametri,
        "base": BASE.name,
        "nota_dettaglio": "dettaglio gate misurato PRIMA della grana: "
                          "la grana non deve gonfiare la metrica",
    })
    (QUI / "gate.json").write_text(json.dumps(g, indent=2, ensure_ascii=False))

    img_prima = Image.fromarray(base)
    img_dopo = Image.fromarray((r.immagine * 255).astype(np.uint8))
    img_dopo.save(QUI / "dopo.png")
    w, h = img_prima.size
    tela = Image.new("RGB", (w * 2 + 12, h + 34), (16, 12, 32))
    tela.paste(img_prima, (0, 34))
    tela.paste(img_dopo, (w + 12, 34))
    d = ImageDraw.Draw(tela)
    d.text((8, 10), f"PRIMA  sat {prima['saturazione']}  det {prima['dettaglio']}"
                    f"  con {prima['contrasto']}", fill=(255, 255, 255))
    d.text((w + 20, 10), f"DOPO 64 strati  sat {dopo['saturazione']}  "
                         f"det {det_pre_grana} pre-grana  con {dopo['contrasto']}",
           fill=(255, 210, 60))
    tela.save(QUI / "prima-dopo.png")

    # Proof video 2s: push-in dichiarato sul frame post (la post e' per-frame
    # nel motore; qui il movimento e' solo camera per mostrare grana/bloom).
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1",
         "-i", str(QUI / "dopo.png"),
         "-vf", "scale=720:1280,zoompan=z='1+0.06*on/47':d=48:"
                "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=540x960:fps=24",
         "-t", "2", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         str(QUI / "proof-2s.mp4")], check=True)

    report = f"""# PostProcessing2 — logiche app/software di post integrate in AION

Modulo originale `post_processing2.py` (numpy/Pillow, zero GPU, zero spend,
niente carta). Meccanismi generici delle app di riferimento ricostruiti
originalmente, nessun codice/asset proprietario:

- **Stack non distruttivo a nodi/livelli** (logica Nuke/After Effects/
  Photoshop): 8 famiglie di passate, ognuna disattivabile e con parametri.
- **Color page selettiva** (logica DaVinci): workflow lineare, tonemap
  filmico ACES approx, qualifier per tinta — ciano Aion spostato a
  grigio-blu, oro e rosso occhio rivale protetti/rinforzati.
- **Post-process volume** (logica Unreal/Unity): bloom a soglia con screen
  (lava/dente oro/occhio), atmosfera viola nelle ombre, vignetta,
  aberrazione cromatica radiale.
- **Dettaglio locale multi-scala** (3 raggi) + **finish film**: grana
  deterministica nei mezzitoni, dither anti-banding, limiter morbido
  anti-clipping.
- **64 micro-strati** (regola Mirko): 8 famiglie x 8 passi di
  interpolazione verso il target; passo massimo misurato
  {r.delta_max_passo_lsb:.2f} LSB medi, contro i salti dei filtri grossi.

## Gate misurato (frame arena v009, benchmark Mecha Cat)

| metrica | prima | dopo | benchmark |
|---|---|---|---|
| saturazione | {prima['saturazione']} | {dopo['saturazione']} | 0.337 |
| dettaglio (pre-grana) | {prima['dettaglio']} | {det_pre_grana} | 0.0562 |
| contrasto | {prima['contrasto']} | {dopo['contrasto']} | 0.155 |
| clipping | {prima['clipping_pct']}% | {dopo['clipping_pct']}% | <8% |

Gate pixel: **{g['gate_pixel']}** (controlli in `gate.json`).
Il dettaglio del gate e' misurato **prima** della grana, cosi' la grana
non gonfia la metrica.

## Iterazioni oneste

1. Prima versione: passate applicate 8 volte a 1/8 di forza -> clipping
   83%, saturazione crollata. Bocciata: le passate non lineari non si
   compongono cosi'. Corretta con interpolazione in 8 micro-strati.
2. Taratura sul gate + controllo visivo: prima versione troppo croccante
   (alone, frange, occhio bruciato) -> bloom/aberrazione/grana ridotti,
   qualifier oro ristretto (colpiva l'occhio arancio del rivale),
   dettaglio locale 2.6 con pesi multi-scala piu' gentili sui raggi larghi.

## Gap onesto

Monitor film-3D resta **FAIL**: e' post-processing su mesh primitive,
non crea sculpt/acting/strand. Dettaglio {det_pre_grana} sopra la soglia
monitor ma sotto il benchmark pieno 0.0562. Proof video: push-in
dichiarato sul frame post, non animazione dei personaggi.
Prossimo: agganciare `applica_post()` come passata obbligatoria
pre-consegna del motore (cache per hash parametri {r.hash_parametri}),
con bloom/atmosfera guidati da depth/AOV veri quando disponibili.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate +
report, PNG/MP4 fuori repo.
"""
    (QUI / "report.md").write_text(report)
    print(json.dumps(g, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
