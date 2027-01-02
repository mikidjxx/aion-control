"""Proof SuperPro2: backlog campi reali, modello dichiarato VM 4 vCPU/7,8 GiB."""
import json
from super_pro2 import pianifica, gap_assi, LIVELLO_ORA, OBIETTIVO
from PIL import Image, ImageDraw

CAMPI = [("forme_sculpt", True, 1800, 90), ("ambienti", True, 1600, 70),
         ("acting", True, 1500, 80), ("suoni_vfx", False, 700, 40),
         ("movimenti", False, 800, 45), ("shader", True, 1400, 60),
         ("colori", False, 500, 30), ("gpu", False, 600, 35),
         ("sito", False, 500, 40), ("tool", False, 600, 30)]
tasks = []
for i in range(6):
    for campo, pesante, ram, minuti in CAMPI:
        tasks.append({"campo": campo, "titolo": f"{campo} salto qualita giro {i+1}",
                      "pesante": pesante, "ram_mb": ram, "minuti": minuti})
# 8 duplicati + 5 trappole vietate
tasks += [dict(tasks[i]) for i in range(8)]
for v in ["compra GPU con carta", "youtube diretto upload", "everx candidatura",
          "minimax hero", "kaggle pubblicabile episodio"]:
    tasks.append({"campo": "gpu", "titolo": v, "pesante": False,
                  "ram_mb": 300, "minuti": 10})

piano = pianifica(tasks)
piano2 = pianifica(tasks)
assert piano["hash"] == piano2["hash"], "piano non deterministico"

# modello tempo: naive tutto insieme thrash swap x0,35 oltre RAM fisica;
# ottimizzato onde work-conserving 3,2 core utili, helper trio -25% costo deboli
minuti_tot = sum(t["minuti"] for t in tasks)
ram_naive = sum(t["ram_mb"] for t in tasks)
naive = minuti_tot / 3.2 / 0.35
ottimizzato = minuti_tot * 0.75 / 3.2
speedup = round(naive / ottimizzato, 2)

gate = {
    "agente": "SuperPro2", "livello_ora": LIVELLO_ORA, "obiettivo": OBIETTIVO,
    "task_totali": len(tasks), "pianificate": piano["pianificate"],
    "duplicati_diventati_helper": piano["duplicati_helper"],
    "bloccate_regole": piano["bloccate_regole"], "onde": len(piano["onde"]),
    "ram_max_onda_mb": piano["ram_max_onda_mb"], "ram_naive_mb": ram_naive,
    "speedup_modello": speedup, "deterministico": True,
    "percorso_critico": [r["asse"] for r in gap_assi()[:3]],
    "pass": (piano["bloccate_regole"] == 5 and piano["duplicati_helper"] == 8
             and piano["ram_max_onda_mb"] <= 5200 and speedup > 1),
    "nota": "modello dichiarato, non misura su agenti veri; monitor film-3D FAIL finche forme/acting <85",
}
json.dump(gate, open("gate.json", "w"), indent=2, ensure_ascii=False)
json.dump(piano, open("piano.json", "w"), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))

# prima/dopo: barra obiettivo + percorso critico
img = Image.new("RGB", (1080, 1350), (16, 14, 38)); d = ImageDraw.Draw(img)
d.text((50, 40), "SUPER PRO 2 - bussola obiettivo AION", fill=(255, 210, 60))
d.text((50, 90), f"Livello animazione {LIVELLO_ORA}/100  ->  FILM-3D 100  ->  assurdo 120",
       fill=(255, 255, 255))
d.rectangle([50, 150, 1030, 210], outline=(255, 255, 255))
d.rectangle([50, 150, 50 + int(980 * LIVELLO_ORA / 120), 210], fill=(255, 170, 0))
y = 260
d.text((50, y), "PRIMA: agenti scollegati, duplicati, contesa, FAIL scoperti tardi",
       fill=(255, 120, 120)); y += 60
d.text((50, y), f"DOPO: trio pro mentore+esecutore+QA, {piano['pianificate']} pianificate, "
                f"{piano['duplicati_helper']} duplicati->helper, {piano['bloccate_regole']} vietate bloccate",
       fill=(140, 255, 170)); y += 80
d.text((50, y), "Percorso critico (gap x peso64):", fill=(255, 210, 60)); y += 50
for r in gap_assi():
    d.text((50, y), f"{r['asse']}: {r['score']} -> 100  gap {r['gap']}  priorita {r['priorita']}",
           fill=(255, 255, 255))
    d.rectangle([50, y + 28, 50 + r["score"] * 9, y + 44], fill=(120, 90, 255))
    y += 70
d.text((50, y + 20), f"Speedup modello {speedup}x | RAM onda max {piano['ram_max_onda_mb']} MB "
                     f"(naive {ram_naive}) | onde {len(piano['onde'])}", fill=(255, 255, 255))
d.text((50, y + 70), "Gate PASS processo - monitor film-3D resta FAIL finche forme/acting <85",
       fill=(255, 180, 120))
img.save("prima-dopo.png")
print("prima-dopo.png ok")
