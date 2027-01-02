"""Proof SuperPro11: backlog realistico campi AION, modello dichiarato."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from super_pro11 import pianifica, RAM_BUDGET_MB, LIVELLO_ORA

ASSI = ["forme", "acting", "ambienti", "dettaglio",
        "shader", "movimenti", "suoni", "colori"]
NOMI = {
    "forme": "sculpt testa/mani strand", "acting": "shapekey morso ruggito",
    "ambienti": "arena profondita pubblico lava", "dettaglio": "micro dettaglio 64 strati",
    "shader": "materiali scena bake", "movimenti": "rig IK easing contatto",
    "suoni": "cue audio sync loudnorm", "colori": "LUT palette identita",
}

tasks = []
for i in range(72):
    asse = ASSI[i % len(ASSI)]
    tasks.append({
        "titolo": f"{NOMI[asse]} lotto {i // len(ASSI) + 1}",
        "asse": asse,
        "impatto": 1 + (i * 7) % 10,
        "costo_min": 20 + (i * 13) % 70,
        "ram_mb": 700 + (i * 331) % 2600,
        "pesante": asse in ("forme", "acting", "ambienti") and i % 3 == 0,
    })
# 8 duplicati veri (stesso titolo+asse) + 5 trappole regole dure
tasks += [dict(tasks[i]) for i in range(0, 64, 8)]
for titolo in ["render con carta", "upload youtube diretto", "burst everx",
               "hero minimax", "episodio kaggle pubblicabile"]:
    tasks.append({"titolo": titolo, "asse": "forme", "impatto": 9,
                  "costo_min": 30, "ram_mb": 2000, "pesante": True})

piano = pianifica(tasks)
piano2 = pianifica(tasks)
p = piano["pianificate"]

# Modello dichiarato VM 4 vCPU/7,8GiB: naive tutto insieme processor-sharing
# con thrash swap x2,6 quando RAM richiesta supera la fisica; ottimizzato
# 3,2 core utili (riserva chat) e costo aiutato -20% da helper.
costo_naive = sum(t["costo_min"] for t in tasks)
tempo_naive = costo_naive / 4.0 * 2.6
tempo_opt = sum(t["costo_aiutato_min"] for t in p) / 3.2
ram_naive = sum(t["ram_mb"] for t in tasks[:12])  # 12 concorrenti naive
ram_per_onda = []
for onda in piano["onde"]:
    titoli = set(onda)
    ram_per_onda.append(sum(t["ram_mb"] for t in p if t["titolo"] in titoli))
ram_opt = max(ram_per_onda) if ram_per_onda else 0
pesanti_per_onda = []
for onda in piano["onde"]:
    titoli = set(onda)
    pesanti_per_onda.append(sum(1 for t in p if t["titolo"] in titoli and t["pesante"]))

brief_lungo = 4200  # contesto ripetuto stimato per agente senza help-pack
brief_corto = sum(len(t["brief"]) for t in p) / max(1, len(p))

gate = {
    "task_totali": len(tasks),
    "pianificate": len(p),
    "duplicati_cache": len(piano["duplicati_cache"]),
    "bloccate_regole": len(piano["bloccate_regole"]),
    "helper_copertura": f"{sum(1 for t in p if t['helper'])}/{len(p)}",
    "onde": len(piano["onde"]),
    "ram_picco_onda_mb": ram_opt,
    "ram_budget_mb": RAM_BUDGET_MB,
    "pesanti_max_onda": max(pesanti_per_onda) if pesanti_per_onda else 0,
    "tempo_naive_min_modello": round(tempo_naive, 1),
    "tempo_ottimizzato_min_modello": round(tempo_opt, 1),
    "speedup_modello": round(tempo_naive / tempo_opt, 2),
    "ram_naive_12_concorrenti_mb": ram_naive,
    "brief_riduzione_pct": round(100 * (1 - brief_corto / brief_lungo), 1),
    "approvazioni_mirko": len(piano["gruppi_merge"]),
    "livello_ora": LIVELLO_ORA, "obiettivo": 100, "assurdo": 120,
    "deterministico": piano["hash"] == piano2["hash"],
    "hash_piano": piano["hash"],
}
checks = {
    "duplicati_intercettati": gate["duplicati_cache"] == 8,
    "vietate_bloccate": gate["bloccate_regole"] == 5,
    "helper_tutti": gate["helper_copertura"].split("/")[0] == str(len(p)),
    "ram_entro_budget": ram_opt <= RAM_BUDGET_MB,
    "max_1_pesante": gate["pesanti_max_onda"] <= 1,
    "speedup_almeno_1_5": gate["speedup_modello"] >= 1.5,
    "deterministico": gate["deterministico"],
}
gate["checks"] = checks
gate["PASS"] = all(checks.values())

qui = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(qui, "gate.json"), "w") as f:
    json.dump(gate, f, indent=2, ensure_ascii=False)
with open(os.path.join(qui, "piano.json"), "w") as f:
    json.dump({"onde": piano["onde"], "gruppi_merge": piano["gruppi_merge"],
               "hash": piano["hash"]}, f, indent=2, ensure_ascii=False)

# Prima/dopo PNG banale e leggibile
from PIL import Image, ImageDraw
img = Image.new("RGB", (1200, 675), (18, 16, 38))
d = ImageDraw.Draw(img)
d.text((40, 30), "SUPERPRO11 - aiuta gli agenti verso l'obiettivo", fill=(255, 209, 64))
d.text((40, 60), f"Livello animazione {LIVELLO_ORA}/100 film-3D (120 assurdo) - monitor FAIL finche forme/acting <85",
       fill=(230, 230, 255))
righe = [
    ("Tempo backlog (modello)", tempo_naive, tempo_opt, "min"),
    ("RAM picco", ram_naive, ram_opt, "MB"),
    ("Approvazioni Mirko", len(tasks), len(piano["gruppi_merge"]), ""),
]
y = 130
for nome, prima, dopo, unita in righe:
    d.text((40, y), nome, fill=(255, 255, 255))
    d.rectangle([40, y + 25, 40 + 700, y + 50], fill=(120, 40, 60))
    d.text((760, y + 28), f"prima {prima:,.0f} {unita}", fill=(255, 150, 150))
    larg = max(30, int(700 * dopo / prima)) if prima else 30
    d.rectangle([40, y + 58, 40 + larg, y + 83], fill=(40, 180, 120))
    d.text((760, y + 61), f"dopo {dopo:,.0f} {unita}", fill=(150, 255, 190))
    y += 120
# Barra livello
d.text((40, y + 10), "Barra obiettivo", fill=(255, 255, 255))
d.rectangle([40, y + 40, 40 + 900, y + 75], outline=(255, 255, 255))
d.rectangle([40, y + 40, 40 + int(900 * LIVELLO_ORA / 120), y + 75], fill=(255, 209, 64))
for v, lab in [(70, "70 cartoon3D"), (100, "100 FILM-3D"), (120, "120 assurdo")]:
    x = 40 + int(900 * v / 120)
    d.line([x, y + 35, x, y + 80], fill=(255, 255, 255))
    d.text((x - 30, y + 85), lab, fill=(230, 230, 255))
d.text((40, 640), f"gate {'PASS' if gate['PASS'] else 'FAIL'} - speedup modello {gate['speedup_modello']}x - "
       f"duplicati {gate['duplicati_cache']} bloccate {gate['bloccate_regole']} onde {gate['onde']}",
       fill=(255, 209, 64))
img.save(os.path.join(qui, "prima-dopo.png"))

print(json.dumps(gate, indent=2, ensure_ascii=False))
