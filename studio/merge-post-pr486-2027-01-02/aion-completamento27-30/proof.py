"""Proof Completamento27-30: audit completamento + piano verso qualita' >=64."""
import glob
import json
import os

from PIL import Image, ImageDraw

from completamento27_30 import ASSI, LIVELLO_BASE, OBIETTIVO, backlog, pianifica

QUI = os.path.dirname(os.path.abspath(__file__))
YOUR = os.path.dirname(QUI)


def audit_cartelle() -> dict:
    cartelle = sorted(glob.glob(os.path.join(YOUR, "aion-*")))
    cartelle = [c for c in cartelle if os.path.isdir(c)]
    complete = quasi = incomplete = 0
    for c in cartelle:
        nomi = os.listdir(c)
        pezzi = [
            any(n.startswith("gate") and n.endswith(".json") for n in nomi),
            any(n.startswith("report") and n.endswith(".md") for n in nomi),
            any(n.endswith(".py") for n in nomi),
            any("prima-dopo" in n and n.endswith(".png") for n in nomi),
        ]
        if all(pezzi):
            complete += 1
        elif sum(pezzi) >= 3:
            quasi += 1
        else:
            incomplete += 1
    return {"cartelle_agente": len(cartelle), "complete": complete,
            "quasi_finite": quasi, "incomplete": incomplete}


def prima_dopo(piano: dict) -> str:
    W, H = 1080, 640
    img = Image.new("RGB", (W, H), (18, 16, 38))
    d = ImageDraw.Draw(img)
    d.text((40, 24), "AION completamento: livello 55,1 -> obiettivo >=64",
           fill=(255, 214, 90))
    assi = list(ASSI)
    y = 90
    for asse in assi:
        prima = piano["assi_prima"][asse]
        dopo = piano["assi_dopo_proiettati"][asse]
        d.text((40, y), asse, fill=(230, 230, 255))
        d.rectangle([220, y, 220 + prima * 7, y + 16], fill=(110, 90, 180))
        d.rectangle([220, y + 20, 220 + dopo * 7, y + 36], fill=(255, 176, 32))
        d.text((240 + dopo * 7, y + 20), f"{prima:.0f}->{dopo:.0f}",
               fill=(255, 255, 255))
        y += 66
    x64 = 220 + 64 * 7
    d.line([x64, 80, x64, y], fill=(64, 224, 208), width=3)
    d.text((x64 - 30, y + 8), "64", fill=(64, 224, 208))
    d.text((40, H - 40),
           f"proiettato {piano['livello_proiettato']}/100  "
           f"minuti {piano['minuti_totali']}  onde {len(piano['onde'])}",
           fill=(200, 200, 230))
    path = os.path.join(QUI, "prima-dopo.png")
    img.save(path)
    return path


def main() -> None:
    audit = audit_cartelle()
    piano = pianifica(backlog())
    piano2 = pianifica(backlog())
    deterministico = piano == piano2
    checks = {
        "livello_proiettato>=64": piano["livello_proiettato"] >= OBIETTIVO,
        "colli_bottiglia_saliti": all(
            piano["assi_dopo_proiettati"][a] > piano["assi_prima"][a]
            for a in ("forme", "acting", "ambienti")),
        "ram_onda<=5200": piano["ram_max_onda_mb"] <= 5200,
        "pesanti_max_onda<=1": piano["pesanti_max_onda"] <= 1,
        "regole_dure_bloccate": len(piano["bloccate_regole"]) == 3,
        "duplicato_cache": len(piano["duplicati_cache"]) == 1,
        "costo<naive": piano["minuti_totali"] < piano["minuti_naive_tutte"],
        "deterministico": deterministico,
        "audit_cartelle>0": audit["cartelle_agente"] > 0,
    }
    gate = {
        "agente": "Completamento27-30",
        "livello_base_misurato": LIVELLO_BASE,
        "obiettivo": OBIETTIVO,
        "livello_proiettato": piano["livello_proiettato"],
        "audit_completamento": audit,
        "piano": piano,
        "checks": checks,
        "pass": all(checks.values()),
        "monitor_film3d": "FAIL finche' forme/acting < 85: proiezione, "
                          "non animazione misurata",
        "zero_spend": True,
        "merge": "nessuno: merge raggruppato con approvazione Mirko",
    }
    with open(os.path.join(QUI, "gate.json"), "w", encoding="utf-8") as f:
        json.dump(gate, f, indent=2, ensure_ascii=False)
    with open(os.path.join(QUI, "piano.json"), "w", encoding="utf-8") as f:
        json.dump(piano, f, indent=2, ensure_ascii=False)
    prima_dopo(piano)
    print(json.dumps({"audit": audit,
                      "livello_proiettato": piano["livello_proiettato"],
                      "scelte": piano["scelte"],
                      "minuti": piano["minuti_totali"],
                      "naive": piano["minuti_naive_tutte"],
                      "onde": len(piano["onde"]),
                      "ram_max": piano["ram_max_onda_mb"],
                      "pass": gate["pass"]}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
