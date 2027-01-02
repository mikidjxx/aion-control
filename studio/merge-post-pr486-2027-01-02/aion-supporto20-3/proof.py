"""Proof Supporto20-3: backlog campi reali AION, modello dichiarato VM 4 vCPU/7,8 GiB."""
import json, hashlib
from pathlib import Path
from PIL import Image, ImageDraw
from supporto20_3 import pianifica, ASSI, LIVELLO_ORA

QUI = Path(__file__).parent
CAMPI = [  # campo, asse, minuti, ram, pesante
    ("fusione", "dettaglio", 45, 2600, True),
    ("forme_sculpt", "forme_sculpt", 60, 3200, True),
    ("acting", "acting", 50, 2400, True),
    ("ambienti", "ambienti", 40, 1800, False),
    ("shader", "shader", 35, 1500, False),
    ("movimenti", "movimenti", 30, 1200, False),
    ("suoni_vfx", "suoni_vfx", 25, 900, False),
    ("colori", "colori", 20, 700, False),
    ("sito", "dettaglio", 30, 800, False),
    ("gpu", "dettaglio", 35, 1000, False),
]
tasks = []
for giro in range(7):
    for campo, asse, minuti, ram, pesante in CAMPI:
        tasks.append({"campo": campo, "asse": asse, "minuti": minuti + giro * 3,
                      "ram_mb": ram, "pesante": pesante,
                      "titolo": f"{campo} passo {giro + 1}"})
# duplicati e trappole regole dure
tasks += [dict(tasks[0]), dict(tasks[1]), dict(tasks[2]), dict(tasks[3]),
          dict(tasks[4]), dict(tasks[5]), dict(tasks[6]), dict(tasks[7])]
for titolo in ["pagare con carta GPU", "youtube diretto upload", "everx candidatura",
               "minimax hero", "hunyuan hero", "kaggle pubblicabile episodio"]:
    tasks.append({"campo": "gpu", "asse": "dettaglio", "minuti": 10,
                  "ram_mb": 500, "pesante": False, "titolo": titolo})

piano = pianifica(tasks)
piano2 = pianifica(tasks)
deterministico = hashlib.sha256(json.dumps(piano["ordine"]).encode()).hexdigest() == \
    hashlib.sha256(json.dumps(piano2["ordine"]).encode()).hexdigest()
speedup = round(piano["tempo_naive_min"] / piano["tempo_modello_min"], 2)
gate = {
    "pass": bool(deterministico and piano["pesanti_max_onda"] <= 1
                 and piano["ram_max_onda_mb"] <= 5200 and piano["bloccate_regole"] == 6
                 and piano["duplicati_cache"] == 8 and piano["ordine"][0].startswith("fusione")),
    "backlog": len(tasks), "pianificate": piano["pianificate"],
    "duplicati_cache": piano["duplicati_cache"], "bloccate_regole": piano["bloccate_regole"],
    "onde": piano["onde"], "ram_max_onda_mb": piano["ram_max_onda_mb"],
    "ram_naive_mb": piano["ram_naive_mb"], "pesanti_max_onda": piano["pesanti_max_onda"],
    "tempo_naive_min": piano["tempo_naive_min"], "tempo_modello_min": piano["tempo_modello_min"],
    "speedup_modello": speedup, "help_pack": len(piano["help_pack"]),
    "pacchetti_merge": piano["pacchetti_merge"], "deterministico": deterministico,
    "livello_ora": LIVELLO_ORA, "assi": ASSI,
    "nota": "modello dichiarato, da rimisurare su coda reale; supporto, non sculpt/acting",
}
(QUI / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
(QUI / "piano.json").write_text(json.dumps(
    {k: piano[k] for k in ("ordine", "onde", "help_pack")}, indent=2, ensure_ascii=False))

# prima/dopo
img = Image.new("RGB", (1080, 640), (18, 16, 38)); d = ImageDraw.Draw(img)
d.text((40, 30), "Supporto20-3: finire prima e meglio", fill=(255, 210, 60))
d.text((40, 60), f"Livello animazione {LIVELLO_ORA}/100 -> 70 -> 100 FILM-3D -> 120 assurdo",
       fill=(230, 230, 255))
righe = [("Tempo backlog naive (min)", piano["tempo_naive_min"], piano["tempo_modello_min"]),
         ("RAM richiesta (MB)", piano["ram_naive_mb"], piano["ram_max_onda_mb"]),
         ("Approvazioni Mirko", len(tasks), piano["pacchetti_merge"])]
y = 130
for nome, prima, dopo in righe:
    d.text((40, y), nome, fill=(200, 200, 230))
    d.rectangle([40, y + 28, 40 + 900, y + 58], fill=(120, 40, 60))
    d.text((50, y + 36), f"PRIMA {prima}", fill=(255, 255, 255))
    larg = max(60, int(900 * dopo / prima))
    d.rectangle([40, y + 66, 40 + larg, y + 96], fill=(30, 160, 120))
    d.text((50, y + 74), f"DOPO {dopo}", fill=(255, 255, 255))
    y += 140
d.text((40, y + 10), f"Speedup modello {speedup}x | onde {piano['onde']} | max 1 pesante | "
       f"duplicati cache {piano['duplicati_cache']} | vietate bloccate {piano['bloccate_regole']}",
       fill=(255, 210, 60))
d.text((40, y + 40), "Fusione proof unica prima: moduli separati non alzano la barra.",
       fill=(230, 230, 255))
img.save(QUI / "prima-dopo.png")
print(json.dumps(gate, indent=2, ensure_ascii=False))
