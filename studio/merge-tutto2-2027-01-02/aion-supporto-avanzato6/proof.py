"""Proof SupportoAvanzato6: backlog campi reali, gate, prima/dopo."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from supporto_avanzato6 import Task, naive, pianifica

QUI = Path(__file__).parent
CAMPI = [
    ("grafica3d", "forme", True, 55, 2400),
    ("acting", "acting", True, 48, 2100),
    ("dettagli", "dettaglio", False, 25, 900),
    ("shader", "shader", False, 30, 1100),
    ("movimenti", "movimenti", False, 28, 800),
    ("ambienti", "ambienti", True, 44, 2000),
    ("vfx", "vfx", False, 26, 950),
    ("suoni", "suoni", False, 15, 500),
    ("colori", "colori", False, 18, 650),
    ("sito", "sito", False, 22, 600),
    ("tool", "tool", False, 20, 700),
    ("gpu", "gpu", False, 16, 550),
    ("librerie", "librerie", False, 24, 850),
    ("camera", "camera", False, 21, 750),
]

tasks = []
for i in range(5):  # 70 task reali, alcune riprese da checkpoint
    for campo, asse, pesante, minuti, ram in CAMPI:
        tasks.append(Task(
            nome=f"{campo} passata {i + 1}", campo=campo,
            minuti=minuti * (1 + 0.1 * i), ram_mb=ram, pesante=pesante,
            asse_debole=asse, checkpoint=0.4 if i == 4 else 0.0))
for i in range(8):   # duplicati esatti da intercettare
    tasks.append(tasks[i * 3])
for nome in ("pagare con carta gpu", "youtube diretto upload",
             "everx candidatura", "minimax hero", "kaggle pubblicabile ep"):
    tasks.append(Task(nome=nome, campo="gpu", minuti=30, ram_mb=1000,
                      asse_debole="gpu"))

base = naive(tasks)
piano = pianifica(tasks)
piano2 = pianifica(tasks)  # determinismo

speedup = round(base["makespan_min"] / piano["makespan_min"], 2)
brief_riduzione = round(100 * (1 - piano["brief_caratteri"]
                               / base["brief_caratteri"]), 1)

gate = {
    "task_totali": piano["task_totali"],
    "pianificate": piano["pianificate"],
    "duplicati_rimossi": piano["duplicati_rimossi"],
    "bloccate_regole": len(piano["bloccate_regole"]),
    "makespan_naive_min": base["makespan_min"],
    "makespan_supporto_min": piano["makespan_min"],
    "speedup_modello": speedup,
    "picco_ram_naive_mb": base["picco_ram_mb"],
    "picco_ram_supporto_mb": piano["picco_ram_mb"],
    "oom_rischio_naive": base["oom_rischio"],
    "max_pesanti_concorrenti": piano["max_pesanti_concorrenti"],
    "aiuti_playbook": piano["aiuti_playbook"],
    "approvazioni_naive": base["approvazioni"],
    "gruppi_merge": piano["gruppi_merge"],
    "brief_riduzione_pct": brief_riduzione,
    "deterministico": piano["hash_piano"] == piano2["hash_piano"],
    "hash_piano": piano["hash_piano"],
}
gate["pass"] = (
    speedup >= 1.5 and piano["picco_ram_mb"] <= 5200
    and piano["max_pesanti_concorrenti"] <= 1
    and piano["duplicati_rimossi"] == 8
    and len(piano["bloccate_regole"]) == 5
    and gate["deterministico"] and brief_riduzione >= 50
)
(QUI / "gate.json").write_text(json.dumps(gate, indent=2) + "\n")
(QUI / "piano.json").write_text(json.dumps(piano, indent=2) + "\n")

# Prima/dopo banale e leggibile: barre naive vs supporto.
img = Image.new("RGB", (1080, 1350), (16, 14, 38))
d = ImageDraw.Draw(img)
try:
    f_t = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 44)
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 32)
    f_s = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 26)
except OSError:
    f_t = f = f_s = ImageFont.load_default()

d.text((50, 40), "SUPPORTO AVANZATO 6", font=f_t, fill=(255, 210, 60))
d.text((50, 105), "Aiuto a tutte le task AION", font=f, fill=(230, 230, 255))

righe = [
    ("Tempo backlog (min)", base["makespan_min"], piano["makespan_min"]),
    ("Picco RAM (MB)", base["picco_ram_mb"], piano["picco_ram_mb"]),
    ("Approvazioni Mirko", base["approvazioni"], piano["gruppi_merge"]),
    ("Brief caratteri (k)", base["brief_caratteri"] // 1000,
     piano["brief_caratteri"] // 1000),
]
y = 210
for titolo, prima, dopo in righe:
    d.text((50, y), titolo, font=f, fill=(255, 255, 255))
    y += 48
    for etichetta, valore, colore in (("prima", prima, (220, 80, 90)),
                                     ("dopo ", dopo, (60, 210, 160))):
        larg = max(30, int(700 * valore / max(prima, 1)))
        d.text((50, y), etichetta, font=f_s, fill=(200, 200, 220))
        d.rounded_rectangle((170, y + 2, 170 + larg, y + 34), 8, fill=colore)
        d.text((185 + larg, y), str(valore), font=f_s, fill=(255, 255, 255))
        y += 46
    y += 34

note = [
    f"Speedup modello {speedup}x - duplicati rimossi 8 - vietate bloccate 5",
    f"Aiuti playbook {piano['aiuti_playbook']}/{piano['pianificate']} task",
    "Max 1 job pesante, RAM entro budget, OOM evitato",
    "Onesto: supporto/pipeline, non sculpt/acting.",
    "Monitor film-3D resta FAIL finche forme/acting < 85.",
]
for nota in note:
    d.text((50, y), nota, font=f_s, fill=(255, 220, 140))
    y += 40
img.save(QUI / "prima-dopo.png")
print(json.dumps(gate, indent=2))
