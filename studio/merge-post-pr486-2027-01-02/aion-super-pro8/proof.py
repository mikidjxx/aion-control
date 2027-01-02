"""Proof SuperPro8: backlog realistico campi AION, modello dichiarato VM 4 vCPU/7,8 GiB."""
import json
import random
from pathlib import Path

from super_pro8 import ASSI, LIVELLO_ORA, pianifica

QUI = Path(__file__).parent
random.seed(20270102)

CAMPI = [
    ("grafica3d", "forme", True), ("sculpt", "forme", True),
    ("acting", "acting", True), ("ambienti", "ambienti", True),
    ("shader", "shader", False), ("dettagli", "shader", False),
    ("movimenti", "movimenti", False), ("vfx", "suoni_vfx", False),
    ("audio", "suoni_vfx", False), ("colori", "colori", False),
    ("camera", "ambienti", False), ("librerie", "movimenti", False),
]

tasks = []
for i in range(60):
    campo, asse, pesante = CAMPI[i % len(CAMPI)]
    tasks.append({
        "nome": f"{campo}-{i // len(CAMPI) + 1} spinta {asse}",
        "campo": campo, "asse": asse, "pesante": pesante,
        "guadagno": round(random.uniform(1.5, 6.0), 2),
        "minuti": random.choice([20, 30, 45, 60, 90]),
        "ram": random.choice([1800, 2400, 3200]) if pesante else random.choice([300, 500, 800]),
        "dipendenze": [f"grafica3d-1 spinta forme"] if campo == "acting" and i >= 12 else [],
    })
# duplicati reali (stesso lavoro chiesto due volte)
tasks += [dict(tasks[0]), dict(tasks[5]), dict(tasks[13]), dict(tasks[20]),
          dict(tasks[31]), dict(tasks[40]), dict(tasks[47]), dict(tasks[55])]
# trappole regole dure
tasks += [
    {"nome": "render con carta cloud", "campo": "gpu", "asse": "forme",
     "guadagno": 9, "minuti": 10, "ram": 500},
    {"nome": "upload youtube diretto api", "campo": "sito", "asse": "colori",
     "guadagno": 9, "minuti": 10, "ram": 500},
    {"nome": "candidatura everx", "campo": "gpu", "asse": "forme",
     "guadagno": 9, "minuti": 10, "ram": 500},
    {"nome": "hero minimax video", "campo": "gpu", "asse": "acting",
     "guadagno": 9, "minuti": 10, "ram": 500},
    {"nome": "episodio kaggle pubblicabile", "campo": "gpu", "asse": "acting",
     "guadagno": 9, "minuti": 10, "ram": 500},
]
# basso valore obiettivo: post cosmetico lungo che non muove la barra
for i in range(6):
    tasks.append({"nome": f"post cosmetico colori passata {i+1}", "campo": "colori",
                  "asse": "colori", "guadagno": 0.2, "minuti": 120, "ram": 600})

piano = pianifica(tasks)
piano2 = pianifica(tasks)

# modello tempo dichiarato: naive tutto insieme (thrash oltre RAM fisica),
# ottimizzato a onde work-conserving su 3,2 core utili (riserva chat)
minuti_pianificate = sum(t["minuti"] for t in tasks
                         if t["nome"] in set(piano["pianificate"]))
ram_naive = sum(t["ram"] for t in tasks)
thrash = 3.5 if ram_naive > 7800 else 1.0
tempo_naive = sum(t["minuti"] for t in tasks) / 4 * thrash
tempo_ott = minuti_pianificate / 3.2
ram_max_onda = max(o["ram_mb"] for o in piano["onde"])

gate = {
    "task_totali": len(tasks),
    "pianificate": len(piano["pianificate"]),
    "duplicati_cache": len(piano["duplicati_cache"]),
    "bloccate_regole": len(piano["bloccate_regole"]),
    "rinviate_basso_valore": len(piano["rinviate_basso_valore"]),
    "onde": len(piano["onde"]),
    "max_pesanti_onda": max(o["pesanti"] for o in piano["onde"]),
    "ram_max_onda_mb": ram_max_onda,
    "ram_naive_mb": ram_naive,
    "tempo_naive_min_modello": round(tempo_naive, 1),
    "tempo_ottimizzato_min_modello": round(tempo_ott, 1),
    "speedup_modello": round(tempo_naive / tempo_ott, 2),
    "livello_ora": LIVELLO_ORA,
    "livello_proiettato": piano["livello_proiettato"],
    "score_assi_proiettati": piano["score_assi_proiettati"],
    "pacchetti_merge": piano["pacchetti_merge"],
    "help_pack": len(piano["help_pack"]),
    "deterministico": piano["hash_piano"] == piano2["hash_piano"],
}
checks = {
    "duplicati_intercettati": gate["duplicati_cache"] == 8,
    "vietate_bloccate": gate["bloccate_regole"] == 5,
    "basso_valore_rinviato": gate["rinviate_basso_valore"] >= 6,
    "max_1_pesante": gate["max_pesanti_onda"] <= 1,
    "ram_entro_budget": ram_max_onda <= 5200,
    "help_pack_tutti": gate["help_pack"] == gate["pianificate"],
    "barra_sale": piano["livello_proiettato"] > LIVELLO_ORA,
    "deterministico": gate["deterministico"],
}
gate["checks"] = checks
gate["gate"] = "PASS" if all(checks.values()) else "FAIL"
(QUI / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
(QUI / "piano.json").write_text(json.dumps(piano, indent=2, ensure_ascii=False))
print(json.dumps(gate, indent=2, ensure_ascii=False))

# prima/dopo PNG
from PIL import Image, ImageDraw

img = Image.new("RGB", (1080, 640), (16, 14, 38))
d = ImageDraw.Draw(img)
d.text((40, 30), "SUPER PRO 8 - navigatore obiettivo agenti AION", fill=(255, 209, 0))
d.text((40, 70), f"Barra animazione {LIVELLO_ORA} -> proiettata {piano['livello_proiettato']} / 100 FILM-3D (120 assurdo)",
       fill=(240, 240, 255))
for i, (nome, a) in enumerate(ASSI.items()):
    y = 120 + i * 52
    d.text((40, y), f"{nome} {a['score']} -> {piano['score_assi_proiettati'][nome]}", fill=(200, 200, 230))
    d.rectangle([300, y, 300 + a["score"] * 6, y + 22], fill=(90, 70, 160))
    d.rectangle([300 + a["score"] * 6, y,
                 300 + piano["score_assi_proiettati"][nome] * 6, y + 22], fill=(255, 170, 0))
d.text((40, 500), f"PRIMA: {len(tasks)} task tutto insieme, RAM richiesta {ram_naive} MB, duplicati+vietate+cosmetico bruciano budget",
       fill=(255, 120, 120))
d.text((40, 535), f"DOPO: {gate['pianificate']} pianificate per valore obiettivo, {gate['onde']} onde max 1 pesante, "
                  f"RAM max {ram_max_onda} MB, speedup modello {gate['speedup_modello']}x",
       fill=(120, 255, 160))
d.text((40, 570), "Modello dichiarato VM 4 vCPU/7,8 GiB. Monitor film-3D FAIL finche' forme/acting < 85.",
       fill=(170, 170, 200))
img.save(QUI / "prima-dopo.png")
