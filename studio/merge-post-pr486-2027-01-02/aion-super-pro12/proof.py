#!/usr/bin/env python3
"""Proof SuperPro12: backlog realistico campi AION, modello dichiarato VM 4vCPU/7,8GiB."""
import hashlib, json, os
from super_pro12 import Task, pianifica, prossimo_traguardo, ASSI, LIVELLO_ORA, PESI64

QUI = os.path.dirname(os.path.abspath(__file__))
CAMPI = [("forme", 90, 2600, True), ("acting", 70, 2200, True),
         ("ambienti", 60, 1800, True), ("shader", 45, 1500, False),
         ("movimenti", 40, 1200, False), ("dettaglio", 35, 1000, False),
         ("suoni_vfx", 30, 900, False), ("colori", 25, 800, False),
         ("camera", 30, 900, False), ("gpu", 50, 1600, True),
         ("sito", 35, 700, False)]
tasks = []
for i in range(6):
    for campo, minuti, ram, pesante in CAMPI:
        tasks.append(Task(f"{campo}-{i+1}", campo, minuti, ram, pesante))
# duplicati e trappole regole dure
tasks += [Task("forme-1", "forme", 90, 2600, True),
          Task("acting-1", "acting", 70, 2200, True),
          Task("shader-2", "shader", 45, 1500),
          Task("gpu-3", "gpu", 50, 1600, True),
          Task("compra gpu con carta", "gpu", 10, 100),
          Task("upload youtube diretto", "sito", 10, 100),
          Task("candidatura everx", "gpu", 10, 100),
          Task("minimax video", "gpu", 10, 100),
          Task("kaggle pubblicabile episodio", "gpu", 10, 100)]
# dipendenze reali: acting dopo forme, dettaglio dopo shader
for t in tasks:
    if t.nome == "acting-2":
        t.dipendenze = ["forme-2"]

piano = pianifica(tasks)
piano2 = pianifica(tasks)
deterministico = json.dumps(piano, sort_keys=True) == json.dumps(piano2, sort_keys=True)
hash_piano = hashlib.sha256(json.dumps(piano, sort_keys=True).encode()).hexdigest()[:16]

# Modello dichiarato: naive tutto insieme thrash RAM oltre fisica (7,8GiB)
ram_naive = sum(t.ram_mb for t in tasks)
minuti_naive = sum(t.minuti for t in tasks) * 2.2  # thrash/contesa
minuti_ott = sum(max(t.minuti for t in tasks if t.nome in onda)
                 for onda in piano["onde"])
soglia, nome_trag = prossimo_traguardo()

gate = {
    "livello_animazione": LIVELLO_ORA, "prossimo_traguardo": [soglia, nome_trag],
    "assi": ASSI, "pesi64_somma": sum(PESI64.values()),
    "task_totali": len(tasks), "pianificate": piano["pianificate"],
    "duplicati_rimossi": len(piano["duplicati"]),
    "vietate_bloccate": len(piano["bloccate"]),
    "onde": len(piano["onde"]), "ram_max_onda_mb": piano["ram_max_onda"],
    "ram_naive_mb": ram_naive, "minuti_modello_naive": round(minuti_naive, 1),
    "minuti_modello_ottimizzato": round(minuti_ott, 1),
    "speedup_modello": round(minuti_naive / minuti_ott, 2),
    "help_pack_copertura": f"{len(piano['help_pack'])}/{piano['pianificate']}",
    "deterministico": deterministico, "hash_piano": hash_piano,
    "pass": bool(deterministico and piano["ram_max_onda"] <= 5200
                 and len(piano["bloccate"]) == 5 and sum(PESI64.values()) == 64),
    "nota": "modello dichiarato, non misura su agenti veri; monitor film-3D FAIL finche' forme/acting <85",
}
with open(os.path.join(QUI, "gate.json"), "w") as f:
    json.dump(gate, f, indent=2, ensure_ascii=False)
with open(os.path.join(QUI, "piano.json"), "w") as f:
    json.dump(piano, f, indent=2, ensure_ascii=False)

# Prima/dopo PNG
from PIL import Image, ImageDraw
img = Image.new("RGB", (1200, 675), (16, 14, 38))
d = ImageDraw.Draw(img)
d.text((40, 30), "SUPERPRO12 - aiuta gli agenti verso l'obiettivo", fill=(255, 210, 60))
d.text((40, 70), f"Livello animazione {LIVELLO_ORA}/100  ->  {soglia} {nome_trag}  ->  100 FILM-3D", fill=(255, 255, 255))
# barra crescita
d.rectangle([40, 110, 1160, 150], outline=(255, 255, 255))
d.rectangle([40, 110, 40 + int(1120 * LIVELLO_ORA / 120), 150], fill=(255, 170, 0))
for s, n in [(50, "50"), (70, "70"), (85, "85"), (100, "100"), (120, "120")]:
    x = 40 + int(1120 * s / 120)
    d.line([x, 105, x, 155], fill=(120, 220, 255)); d.text((x - 12, 160), n, fill=(120, 220, 255))
righe = [
    f"PRIMA: {len(tasks)} task tutto insieme, RAM richiesta {ram_naive} MB (OOM), duplicati e vietate bruciano CPU",
    f"DOPO:  {piano['pianificate']} pianificate in {len(piano['onde'])} onde, max 1 pesante, RAM onda <= {piano['ram_max_onda']} MB",
    f"Duplicati rimossi {len(piano['duplicati'])} - vietate bloccate {len(piano['bloccate'])}/5 - help-pack {gate['help_pack_copertura']}",
    f"Tempo modello {gate['minuti_modello_naive']} -> {gate['minuti_modello_ottimizzato']} min (speedup {gate['speedup_modello']}x dichiarato)",
    "Assi deboli aiutati prima: forme 45, ambienti 48, acting 52 (priorita' 64 strati)",
    "Gate PASS processo - monitor film-3D resta FAIL finche' forme/acting < 85",
]
for i, r in enumerate(righe):
    d.text((40, 220 + i * 55), r, fill=(235, 235, 245))
img.save(os.path.join(QUI, "prima-dopo.png"))
print(json.dumps(gate, indent=2, ensure_ascii=False))
