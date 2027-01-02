#!/usr/bin/env python3
"""Proof Completamento23-30: piano ottimo >=64 + audit reale + prima/dopo."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from completamento23_30 import (ASSI, OBIETTIVO, SOGLIE_MIN, audit_completezza,
                                livello, ottimizza)

OUT = Path(__file__).resolve().parent


def font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def main():
    piano = ottimizza()
    audit = audit_completezza()
    liv_ora = livello(ASSI)
    liv_dopo = piano["livello_proiettato"]
    # determinismo: seconda esecuzione identica
    deterministico = ottimizza() == piano

    gate = {
        "task": "Completamento23-30",
        "livello_ora": liv_ora,
        "livello_proiettato": liv_dopo,
        "obiettivo_minimo": OBIETTIVO,
        "raggiunge_64_proiettato": liv_dopo >= OBIETTIVO,
        "soglie_assi_deboli": SOGLIE_MIN,
        "soglie_rispettate": all(
            piano["assi_proiettati"][a] >= s for a, s in SOGLIE_MIN.items()),
        "interventi_scelti": piano["scelti"],
        "costo_minuti_stimati": piano["costo_minuti"],
        "onde": piano["onde"],
        "assi_ora": {n: s for n, s, _ in ASSI},
        "assi_proiettati": piano["assi_proiettati"],
        "audit_cartelle": {k: audit[k] for k in
                           ("cartelle_totali", "complete", "incomplete")},
        "deterministico": deterministico,
        "monitor_film3d": "FAIL finche' forme/acting < 85; 64 e' proiezione "
                          "del piano, non score Monitor misurato",
        "zero_spend": True,
        "pass": bool(liv_dopo >= OBIETTIVO and deterministico
                     and all(piano["assi_proiettati"][a] >= s
                             for a, s in SOGLIE_MIN.items())),
    }
    (OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    (OUT / "piano.json").write_text(json.dumps(
        {"piano": piano, "audit": audit}, indent=2, ensure_ascii=False))

    # prima/dopo barre assi
    img = Image.new("RGB", (1200, 830), (16, 14, 38))
    d = ImageDraw.Draw(img)
    d.text((50, 30), "AION completamento: qualita' verso 64+",
           font=font(36), fill=(255, 205, 40))
    d.text((50, 85), f"Livello ora {liv_ora}  ->  proiettato {liv_dopo} "
                     f"(obiettivo >= {OBIETTIVO:.0f}, film-3D = 100)",
           font=font(26), fill=(225, 225, 245))
    y = 150
    for nome, score, peso in ASSI:
        dopo = piano["assi_proiettati"][nome]
        d.text((50, y), f"{nome} (peso {peso})", font=font(24),
               fill=(235, 235, 250))
        d.rectangle([50, y + 32, 50 + score * 7, y + 52], fill=(110, 110, 160))
        d.rectangle([50, y + 56, 50 + dopo * 7, y + 76], fill=(255, 180, 30))
        d.text((770, y + 34), f"{score} -> {dopo}", font=font(26),
               fill=(255, 220, 120))
        y += 86
    d.text((50, y + 6), "Grigio = ora, oro = dopo piano (proiezione, "
                        "Monitor deve ri-punteggiare la proof fusa)",
           font=font(21), fill=(190, 190, 215))
    img.save(OUT / "prima-dopo.png")

    righe = [
        "# Completamento23-30 — ottimizzazione qualita' almeno 64",
        "",
        f"- Livello ora (assi barra aggiornati): **{liv_ora}/100** "
        "(gate.json barra fermo a 55.1, script a 58.6).",
        f"- Livello proiettato col piano ottimo: **{liv_dopo}/100** "
        f"(obiettivo >= {OBIETTIVO:.0f} raggiunto in proiezione).",
        f"- Costo stimato piano: {piano['costo_minuti']} minuti VM, "
        f"{len(piano['scelti'])} interventi in {len(piano['onde'])} onde "
        "(max 1 job pesante/onda).",
        f"- Audit reale cartelle agente: {audit['cartelle_totali']} totali, "
        f"{audit['complete']} complete 4/4, {audit['incomplete']} incomplete "
        "da completare/escludere prima del merge.",
        "",
        "## Interventi scelti (ricerca esatta, costo minimo)",
    ]
    for onda, nomi in piano["onde"].items():
        righe.append(f"- Onda {onda}: " + "; ".join(nomi))
    righe += [
        "",
        "## Assi ora -> proiettati",
    ]
    for nome, score, peso in ASSI:
        righe.append(f"- {nome} (peso {peso}): {score} -> "
                     f"{piano['assi_proiettati'][nome]}")
    righe += [
        "",
        "**Gap onesto:** 64+ e' proiezione del piano di fusione, non qualita' "
        "visiva misurata. Il livello vero sale solo quando la proof unica "
        "fusa (sculpt/acting/ambienti in scena, non moduli separati) viene "
        "ri-punteggiata dal Monitor; monitor film-3D resta FAIL finche' "
        "forme/acting < 85. Zero spend, niente carta, nessun merge: moduli "
        "leggeri nel merge raggruppato con approvazione Mirko, PNG/piano "
        "fuori repo.",
    ]
    (OUT / "report.md").write_text("\n".join(righe) + "\n")
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
