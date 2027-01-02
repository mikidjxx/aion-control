#!/usr/bin/env python3
"""Proof Completamento26-30: audit reale + piano >=64 + prima/dopo + gate."""
import hashlib
import json
import os

from PIL import Image, ImageDraw

from completamento26_30 import (
    ASSI, LIVELLO_UFFICIALE, TARGET, audit_cartelle, piano_qualita,
    pianifica, task_da_piano,
)

QUI = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.expanduser("~/workspace/your_files")


def prima_dopo(piano, audit, percorso):
    img = Image.new("RGB", (1080, 1350), (16, 14, 38))
    d = ImageDraw.Draw(img)
    d.text((48, 36), "AION completamento + ottimizzazione", fill=(255, 210, 80))
    d.text((48, 70), f"livello ufficiale {LIVELLO_UFFICIALE}/100  ->  target >={TARGET:.0f}",
           fill=(235, 235, 245))
    d.text((48, 98), f"proiezione piano {piano['proiezione']}/100 (solo se guadagni misurati)",
           fill=(160, 230, 255))
    y = 150
    for nome, score, peso, costo, guadagno, _ in ASSI:
        d.text((48, y), f"{nome} {score} -> {score + guadagno}", fill=(235, 235, 245))
        # barra prima (viola) e dopo (oro), scala 0..100 su 700px
        d.rectangle([48, y + 24, 48 + 700, y + 40], outline=(90, 90, 130))
        d.rectangle([48, y + 24, 48 + int(7 * score), y + 40], fill=(120, 90, 220))
        d.rectangle([48, y + 44, 48 + 700, y + 60], outline=(90, 90, 130))
        d.rectangle([48, y + 44, 48 + int(7 * (score + guadagno)), y + 60],
                    fill=(255, 190, 60))
        # tacca target 64
        x64 = 48 + int(7 * TARGET)
        d.line([x64, y + 20, x64, y + 64], fill=(80, 255, 170), width=3)
        y += 92
    totale = max(audit["totale"], 1)
    pct = round(100 * len(audit["complete"]) / totale, 1)
    d.text((48, y + 16),
           f"cartelle agente {audit['totale']}: complete {len(audit['complete'])} "
           f"({pct}%), incomplete {len(audit['incomplete'])} da chiudere prima",
           fill=(235, 235, 245))
    d.rectangle([48, y + 48, 48 + 700, y + 72], outline=(90, 90, 130))
    d.rectangle([48, y + 48, 48 + int(7 * pct), y + 72], fill=(80, 200, 255))
    d.text((48, y + 92), "verde = target 64 | viola = prima | oro = dopo piano",
           fill=(180, 180, 200))
    img.save(percorso)


def main():
    audit = audit_cartelle(ROOT)
    piano = piano_qualita()
    task = task_da_piano(piano, audit)
    esito = pianifica(task)
    esito2 = pianifica(task_da_piano(piano, audit))
    deterministico = esito == esito2
    quasi = [x for x in audit["incomplete"] if len(x["manca"]) == 1]
    prima_dopo(piano, audit, os.path.join(QUI, "prima-dopo.png"))

    checks = {
        "proiezione_almeno_64": piano["proiezione"] >= TARGET,
        "colli_bottiglia_prima": piano["passi"][0]["asse"] in ("forme", "acting", "ambienti"),
        "vietate_bloccate_tutte": esito["vietate_bloccate"] == 7,
        "duplicato_in_cache": esito["duplicati_cache"] >= 1,
        "deterministico": deterministico,
        "audit_reale": audit["totale"] > 0,
        "onde_anti_contesa": all(len(o) <= 4 for o in esito["onde"]),
    }
    gate = {
        "agente": "Completamento26-30",
        "gate": "PASS" if all(checks.values()) else "FAIL",
        "checks": checks,
        "livello_ufficiale": LIVELLO_UFFICIALE,
        "target": TARGET,
        "proiezione_piano": piano["proiezione"],
        "cartelle_totale": audit["totale"],
        "cartelle_complete": len(audit["complete"]),
        "cartelle_incomplete": len(audit["incomplete"]),
        "quasi_complete_manca_1": len(quasi),
        "pianificate": esito["pianificate"],
        "duplicati_cache": esito["duplicati_cache"],
        "vietate_bloccate": esito["vietate_bloccate"],
        "onde": len(esito["onde"]),
        "gruppi_merge": esito["gruppi_merge"],
        "zero_spend": True,
        "merge_eseguito": False,
        "monitor_film3d": "FAIL finche forme/acting <85 su proof unica fusa",
    }
    with open(os.path.join(QUI, "gate.json"), "w", encoding="utf-8") as f:
        json.dump(gate, f, indent=2, ensure_ascii=False)
    piano_out = {"piano_qualita": piano, "esito": esito,
                 "quasi_complete": quasi[:20],
                 "hash": hashlib.sha256(
                     json.dumps(esito, sort_keys=True).encode()).hexdigest()[:16]}
    with open(os.path.join(QUI, "piano.json"), "w", encoding="utf-8") as f:
        json.dump(piano_out, f, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
