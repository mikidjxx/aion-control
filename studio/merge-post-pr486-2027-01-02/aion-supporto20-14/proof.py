"""Proof Supporto20-14: backlog realistico campi AION, modello dichiarato."""
import json
from pathlib import Path

from PIL import Image, ImageDraw

from supporto20_14 import RAM_BUDGET_MB, Task, pianifica

QUI = Path(__file__).parent
CAMPI = [  # campo, asse, minuti base, ram, pesante
    ("forme", "forme", 95, 2600, True), ("acting", "acting", 80, 2200, True),
    ("ambienti", "ambienti", 70, 1800, True), ("shader", "shader", 55, 1400, False),
    ("movimenti", "movimenti", 50, 1100, False), ("suoni_vfx", "suoni_vfx", 45, 900, False),
    ("colori", "colori", 30, 700, False), ("motore", "motore", 40, 800, False),
    ("sito", "motore", 35, 600, False), ("tool", "motore", 25, 500, False),
]

tasks = []
for i in range(7):
    for campo, asse, minuti, ram, pesante in CAMPI:
        dep = (f"{campo} giro {i-1}",) if i and campo in ("forme", "acting") else ()
        tasks.append(Task(f"{campo} giro {i}", campo, minuti + (i * 7) % 23,
                          ram + (i * 130) % 500, pesante and i % 2 == 0, dep, asse))
# 8 duplicati + 5 trappole regole dure
tasks += [Task(f"{c} giro 0", c, 60, 1000, False, (), a) for c, a, *_ in CAMPI[:8]]
tasks += [Task(n, "motore", 30, 500) for n in (
    "compra crediti con carta", "upload youtube diretto", "candidatura everx",
    "hero minimax", "episodio kaggle pubblicabile")]

piano = pianifica(tasks)
piano2 = pianifica(tasks)

# Modello naive dichiarato: tutto insieme su 4 vCPU, thrash swap oltre RAM fisica.
cpu_tot = sum(t.minuti for t in tasks)
ram_naive = sum(t.ram_mb for t in tasks)
thrash = 1.0 + max(0.0, ram_naive / 7800 - 1.0) * 0.55
tempo_naive = round(cpu_tot / 4 * thrash, 1)
tempo_opt = piano["tempo_modello_min"]
speedup = round(tempo_naive / tempo_opt, 2)

gate = {
    "task_totali": len(tasks), "pianificate": piano["pianificate"],
    "duplicati_cache": piano["duplicati_cache"],
    "bloccate_regole": piano["bloccate_regole"],
    "onde": len(piano["onde"]), "ram_max_onda_mb": piano["ram_max_onda_mb"],
    "ram_budget_mb": RAM_BUDGET_MB, "pesanti_max_onda": piano["pesanti_max_onda"],
    "ram_naive_mb": ram_naive, "tempo_naive_min": tempo_naive,
    "tempo_ottimizzato_min": tempo_opt, "speedup_modello": speedup,
    "help_pack_copertura": f"{len(piano['help_pack'])}/{piano['pianificate']}",
    "approvazioni_naive": len(tasks), "gruppi_merge": piano["gruppi_merge"],
    "deterministico": piano["hash"] == piano2["hash"],
    "livello_animazione": "55,1/100 -> target 100 film-3D (120 assurdo)",
}
gate["pass"] = bool(
    gate["duplicati_cache"] == 8 and gate["bloccate_regole"] == 5
    and gate["ram_max_onda_mb"] <= RAM_BUDGET_MB
    and gate["pesanti_max_onda"] <= 1 and speedup > 1.5
    and gate["deterministico"]
    and len(piano["help_pack"]) == piano["pianificate"])
(QUI / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
(QUI / "piano.json").write_text(json.dumps(piano, indent=2, ensure_ascii=False))

# Prima/dopo
img = Image.new("RGB", (960, 540), (16, 14, 38))
d = ImageDraw.Draw(img)
d.text((36, 28), "Supporto20-14: finire prima e meglio", fill=(255, 210, 63))
d.text((36, 58), "Livello animazione 55,1/100 -> 100 film-3D | max 1 pesante/onda | RAM <= 5200 MB",
       fill=(220, 220, 240))
righe = [
    ("Tempo backlog (min, modello)", tempo_naive, tempo_opt),
    ("RAM richiesta (MB)", ram_naive, piano["ram_max_onda_mb"]),
    ("Approvazioni Mirko", len(tasks), piano["gruppi_merge"]),
    ("Duplicati rifatti", 8, 0),
]
y = 120
for label, prima, dopo in righe:
    d.text((36, y), label, fill=(255, 255, 255))
    larg = 520
    d.rectangle([36, y + 24, 36 + larg, y + 44], fill=(150, 60, 80))
    if dopo:
        d.rectangle([36, y + 50, 36 + larg * dopo / max(prima, 1), y + 70],
                    fill=(60, 200, 140))
    d.text((580, y + 24), f"prima {prima}", fill=(255, 170, 180))
    d.text((580, y + 50), f"dopo {dopo}", fill=(170, 255, 210))
    y += 100
d.text((36, y + 6), f"Speedup modello {speedup}x | onde {len(piano['onde'])} | "
                    f"help-pack {gate['help_pack_copertura']} | gate "
                    f"{'PASS' if gate['pass'] else 'FAIL'}",
       fill=(255, 210, 63))
img.save(QUI / "prima-dopo.png")

report = f"""# Supporto20-14 — finire prima e meglio

Supporto alle attivita' degli altri agenti: percorso critico sugli assi deboli
(forme 45, ambienti 48, acting 52), limite WIP anti-contesa, gate proxy al 5%
del costo, help-pack per asse debole con Definition of Done unica, dedup,
regole dure fail-closed, merge raggruppati ~5 task = 1 approvazione Mirko.

## Proof (modello dichiarato, VM 4 vCPU/7,8 GiB)
- Backlog {len(tasks)} task campi reali + 8 duplicati + 5 trappole:
  pianificate {piano['pianificate']}, duplicati cache {piano['duplicati_cache']},
  vietate bloccate {piano['bloccate_regole']}/5, onde {len(piano['onde'])}.
- RAM max onda {piano['ram_max_onda_mb']} MB entro budget {RAM_BUDGET_MB}
  (naive {ram_naive} MB richiesti = thrash/OOM), pesanti max/onda
  {piano['pesanti_max_onda']}.
- Tempo modello {tempo_naive} -> {tempo_opt} min (speedup {speedup}x,
  baseline tutto-insieme con thrash swap: da rimisurare su coda reale).
- Help-pack {gate['help_pack_copertura']}, approvazioni {len(tasks)} ->
  {piano['gruppi_merge']} gruppi merge, piano deterministico.
- Gate: {'PASS' if gate['pass'] else 'FAIL'}.

## Gap onesto
Supporto/processo: ordina, soccorre e decongestiona le attivita', non crea
sculpt/acting. Livello animazione resta 55,1/100, monitor film-3D FAIL finche'
forme/acting < 85. Prossimo: agganciare `pianifica()`/`help_pack()` alla coda
dell'agente indipendente AION Core e alla sezione `#gestione`, misurare su
backlog reale. Nel merge raggruppato con approvazione Mirko:
modulo + proof + gate + report, PNG/piano fuori repo.
"""
(QUI / "report.md").write_text(report)
print(json.dumps(gate, indent=2, ensure_ascii=False))
