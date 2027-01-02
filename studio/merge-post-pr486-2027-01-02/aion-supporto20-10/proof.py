"""Proof Supporto20-10: backlog campi reali AION, gate e prima/dopo."""
import hashlib
import json
import os

from PIL import Image, ImageDraw

from supporto20_10 import LIVELLO, OBIETTIVO, pianifica, tempo_modello

QUI = os.path.dirname(os.path.abspath(__file__))
CAMPI = ["forme", "ambienti", "acting", "suoni_vfx", "movimenti",
         "shader", "colori", "dettaglio", "gpu", "sito"]
AZIONI = ["sculpt scena", "gate proxy", "helper asse debole", "proof prima/dopo",
          "fusione moduli", "test click", "merge raggruppato"]


def backlog():
    tasks = []
    for i in range(70):
        campo = CAMPI[i % len(CAMPI)]
        tasks.append({
            "titolo": f"{campo} {AZIONI[i % len(AZIONI)]} #{i // len(CAMPI) + 1}",
            "campo": campo,
            "minuti": 20 + (i * 7) % 70,
            "ram_mb": 600 + (i * 137) % 2200,
            "pesante": campo in ("forme", "acting", "shader") and i % 3 == 0,
        })
    tasks += [dict(tasks[i]) for i in range(8)]  # duplicati
    for nome in ["pagare con carta GPU", "YouTube diretto upload", "EverX candidatura",
                 "MiniMax hero", "Hunyuan hero", "Kaggle pubblicabile episodio"]:
        tasks.append({"titolo": nome, "campo": "gpu", "minuti": 30,
                      "ram_mb": 1000, "pesante": True})
    return tasks


def main():
    tasks = backlog()
    piano = pianifica(tasks)
    piano2 = pianifica(tasks)
    naive, ottimizzato, ram_naive = tempo_modello(tasks, piano)
    speedup = round(naive / ottimizzato, 2)
    hash_piano = hashlib.sha256(json.dumps(piano["onde"]).encode()).hexdigest()[:16]
    deterministico = piano["onde"] == piano2["onde"]

    gate = {
        "livello_animazione": LIVELLO, "obiettivo": OBIETTIVO,
        "task_totali": len(tasks), "pianificate": piano["pianificate"],
        "duplicati_rimossi": len(piano["duplicati"]),
        "vietate_bloccate": len(piano["bloccate"]),
        "onde": len(piano["onde"]),
        "ram_max_onda_mb": piano["ram_max_onda_mb"],
        "ram_naive_mb": ram_naive,
        "pesanti_max_onda": piano["pesanti_max_onda"],
        "tempo_naive_min_modello": naive,
        "tempo_ottimizzato_min_modello": ottimizzato,
        "speedup_modello": speedup,
        "help_pack": len(piano["help_pack"]),
        "gruppi_merge": piano["gruppi_merge"],
        "piano_deterministico": deterministico, "hash_piano": hash_piano,
    }
    checks = {
        "duplicati_8": gate["duplicati_rimossi"] == 8,
        "vietate_6": gate["vietate_bloccate"] == 6,
        "ram_entro_budget": gate["ram_max_onda_mb"] <= 5200,
        "max_1_pesante": gate["pesanti_max_onda"] <= 1,
        "help_pack_tutte": gate["help_pack"] == gate["pianificate"],
        "speedup_sopra_1": speedup > 1.0,
        "deterministico": deterministico,
    }
    gate["checks"] = checks
    gate["PASS"] = all(checks.values())

    with open(os.path.join(QUI, "gate.json"), "w") as f:
        json.dump(gate, f, indent=2, ensure_ascii=False)
    with open(os.path.join(QUI, "piano.json"), "w") as f:
        json.dump(piano, f, indent=2, ensure_ascii=False)

    img = Image.new("RGB", (1080, 640), (16, 14, 38))
    d = ImageDraw.Draw(img)
    d.text((40, 30), "Supporto20-10: finire prima e meglio", fill=(255, 210, 60))
    d.text((40, 70), f"Livello animazione {LIVELLO}/100 -> FILM-3D {OBIETTIVO:.0f} (assurdo 120)",
           fill=(240, 240, 255))
    # barra livello
    d.rectangle([40, 110, 1040, 140], outline=(120, 110, 200))
    d.rectangle([40, 110, 40 + int(1000 * LIVELLO / 120), 140], fill=(255, 170, 40))
    righe = [
        ("PRIMA naive tutto insieme", f"{naive:.0f} min modello, RAM richiesta {ram_naive} MB (thrash/OOM)"),
        ("DOPO onde anti-contesa", f"{ottimizzato:.0f} min modello, RAM max onda {gate['ram_max_onda_mb']} MB"),
        ("Speedup modello", f"{speedup}x (da rimisurare su coda reale)"),
        ("Task", f"{gate['pianificate']} pianificate, {gate['duplicati_rimossi']} duplicati cache, "
                 f"{gate['vietate_bloccate']} vietate bloccate, {gate['onde']} onde"),
        ("Aiuto", f"help-pack {gate['help_pack']}/{gate['pianificate']} asse debole, max 1 pesante/onda"),
        ("Merge", f"{gate['gruppi_merge']} gruppi raggruppati, approvazione Mirko"),
        ("Gate", "PASS" if gate["PASS"] else "FAIL"),
    ]
    y = 180
    for titolo, valore in righe:
        d.text((40, y), titolo, fill=(150, 220, 255))
        d.text((40, y + 24), valore, fill=(240, 240, 255))
        y += 62
    img.save(os.path.join(QUI, "prima-dopo.png"))
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
