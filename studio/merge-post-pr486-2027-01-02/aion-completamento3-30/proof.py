#!/usr/bin/env python3
"""Proof Completamento3-30: gate + prima/dopo + piano.json."""
import json
from pathlib import Path

from PIL import Image, ImageDraw

from completamento3_30 import ASSI_ATTUALI, LIVELLO_ATTUALE, SOGLIA, piano

QUI = Path(__file__).resolve().parent
ETICHETTE = {
    "forme": "Forme/sculpt", "acting": "Acting", "ambienti": "Ambienti",
    "movimenti": "Movimenti", "shader": "Shader", "suoni_vfx": "Suoni/VFX",
    "colori": "Colori",
}


def prima_dopo(p: dict) -> None:
    W, H = 1080, 760
    img = Image.new("RGB", (W, H), (16, 14, 38))
    d = ImageDraw.Draw(img)
    d.text((40, 28), "AION completamento: livello 55.1 -> proiezione >= 64",
           fill=(255, 209, 64))
    d.text((40, 56), "modello di piano, non qualita misurata - film-3D 100 resta FAIL",
           fill=(190, 190, 220))
    y = 110
    for asse, prima in ASSI_ATTUALI.items():
        dopo = p["assi_proiettati"][asse]
        d.text((40, y), ETICHETTE[asse], fill=(235, 235, 245))
        d.rectangle([300, y, 300 + prima * 6, y + 16], fill=(110, 90, 200))
        d.rectangle([300, y + 22, 300 + dopo * 6, y + 38], fill=(255, 170, 40))
        d.text((920, y), f"{prima} -> {dopo:g}", fill=(235, 235, 245))
        y += 66
    # barra livello con soglia 64 e film-3D 100
    y += 10
    d.text((40, y), "Livello", fill=(235, 235, 245))
    d.rectangle([300, y, 300 + LIVELLO_ATTUALE * 6, y + 18], fill=(110, 90, 200))
    d.rectangle([300, y + 24, 300 + p["livello_proiettato"] * 6, y + 42],
                fill=(64, 220, 160))
    for valore, testo in ((SOGLIA, "64"), (100, "100 film-3D")):
        x = 300 + valore * 6
        d.line([x, y - 8, x, y + 52], fill=(255, 90, 90), width=3)
        d.text((x - 18, y + 58), testo, fill=(255, 140, 140))
    d.text((920, y), f"{LIVELLO_ATTUALE} -> {p['livello_proiettato']}",
           fill=(235, 235, 245))
    img.save(QUI / "prima-dopo.png")


def main() -> None:
    p1, p2 = piano(), piano()
    checks = {
        "proiezione_almeno_64": p1["livello_proiettato"] >= SOGLIA,
        "pesi_somma_64": sum(p1["pesi_64"].values()) == 64,
        "copertura_ogni_asse": all(
            p1["assi_proiettati"][a] > ASSI_ATTUALI[a] for a in ASSI_ATTUALI),
        "vietate_bloccate_5": p1["vietate_bloccate"] == 5,
        "duplicati_rimossi_2": p1["duplicati_rimossi"] == 2,
        "ram_onda_entro_5200": p1["ram_max_onda_mb"] <= 5200,
        "max_1_pesante_onda": p1["pesanti_max_onda"] <= 1,
        "deterministico": p1 == p2,
        "film3d_fail_dichiarato": "FAIL" in p1["monitor_film3d"],
    }
    gate = {
        "pass": all(checks.values()),
        "checks": checks,
        "livello_attuale": LIVELLO_ATTUALE,
        "soglia": SOGLIA,
        "livello_proiettato": p1["livello_proiettato"],
        "assi_proiettati": p1["assi_proiettati"],
        "task_scelte": p1["task_scelte"],
        "onde": len(p1["onde"]),
        "minuti_totali_modello": p1["minuti_totali"],
        "zero_spend": True,
        "merge": "nessuno, solo pacchetto raggruppato con approvazione Mirko",
        "gap": "proiezione modello; livello reale sale solo a proof unica "
               "fusa con gate Monitor PASS, forme/acting <85 = film-3D FAIL",
    }
    prima_dopo(p1)
    (QUI / "piano.json").write_text(json.dumps(p1, indent=2, ensure_ascii=False))
    (QUI / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
