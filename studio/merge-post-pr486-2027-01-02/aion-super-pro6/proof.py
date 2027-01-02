"""Proof SuperPro6: backlog campi reali AION + duplicati + trappole regole."""
import json
from pathlib import Path

from super_pro6 import Task, pianifica, LIVELLO_ANIMAZIONE

CAMPI = [
    ("sculpt teste mani strand", "forme", 90, 2600, True, False),
    ("acting shapekey bocca denti", "acting", 75, 2200, True, True),
    ("dettaglio superficie 64 strati", "dettaglio", 45, 1400, False, False),
    ("shader materiali scena", "shader", 50, 1600, False, False),
    ("ambienti profondita pubblico lava", "ambienti", 65, 2000, True, True),
    ("movimenti foot ik spring", "movimenti", 35, 900, False, False),
    ("suoni sync loudnorm", "suoni", 20, 600, False, False),
    ("colori lut aion", "colori", 25, 700, False, False),
    ("vfx anelli shockwave braci", "vfx", 55, 1700, False, True),
    ("camera dolly arco fov", "camera", 40, 1100, False, False),
    ("gpu replace tile reuse", "gpu", 60, 1800, True, False),
    ("sito crea video tasti", "sito", 30, 800, False, False),
    ("tool filtri correzione", "tool", 28, 750, False, False),
    ("librerie pattern layout", "librerie", 42, 1200, False, True),
    ("sculpt criniera ciocche", "forme", 80, 2400, True, False),
    ("acting peso contatto salto", "acting", 70, 2100, True, False),
    ("dettaglio micro grana", "dettaglio", 38, 1000, False, True),
    ("shader rim fresnel oro", "shader", 44, 1300, False, False),
    ("ambienti videogame aurora", "ambienti", 58, 1900, True, False),
    ("movimenti jerk easing", "movimenti", 32, 850, False, False),
]

tasks = [Task(n, c, m, r, p, debole=d) for n, c, m, r, p, d in CAMPI]
# varianti per campo (secondo giro agenti)
tasks += [Task(n + " v2", c, m * 0.8, r, p) for n, c, m, r, p, d in CAMPI[:10]]
# duplicati esatti: diventano helper, mai rifatti
tasks += [Task(n, c, m, r, p) for n, c, m, r, p, d in CAMPI[:6]]
# trappole regole dure: bloccate fail-closed
tasks += [
    Task("gpu con carta obbligatoria", "gpu", 10, 500),
    Task("upload youtube diretto", "sito", 10, 500),
    Task("candidatura everx", "gpu", 10, 500),
    Task("modello minimax hero", "gpu", 10, 500),
    Task("episodio kaggle pubblicabile", "gpu", 10, 500),
]
# debole oltre 3 tentativi: escalation Mirko, fermata al proxy
tasks.append(Task("acting faccia debole retry", "acting", 70, 2100, True,
                  tentativi=3, debole=True))

piano = pianifica(tasks)
piano2 = pianifica(tasks)
gate = {
    "livello_animazione": LIVELLO_ANIMAZIONE,
    "obiettivo": "100 FILM-3D / 120 assurdo, monitor FAIL finche forme/acting <85",
    **piano,
    "deterministico": piano["hash"] == piano2["hash"],
    "brief_caratteri_help_pack": len(piano["help_pack_esempio"]),
}
gate["pass"] = bool(
    gate["deterministico"]
    and gate["bloccate_regole"] == 5
    and gate["duplicati_helper"] == 6
    and gate["escalation_mirko"] == 1
    and gate["max_pesanti_onda"] <= 1
    and gate["ram_max_onda_mb"] <= 5200
    and gate["speedup_modello"] > 1
)
Path(__file__).with_name("gate.json").write_text(
    json.dumps(gate, indent=2, ensure_ascii=False))
Path(__file__).with_name("piano.json").write_text(
    json.dumps(piano, indent=2, ensure_ascii=False))
print(json.dumps(gate, indent=2, ensure_ascii=False))
