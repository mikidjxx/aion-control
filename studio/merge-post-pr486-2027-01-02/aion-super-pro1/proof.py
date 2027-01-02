#!/usr/bin/env python3
"""Proof SuperPro1: backlog realistico campi AION, modello dichiarato VM 4vCPU/7,8GiB."""
import json
from pathlib import Path
from super_pro1 import Task, pianifica, brief_compatto, ASSI, LIVELLO

CAMPI = [("grafica3d", True), ("acting", True), ("ambienti", True), ("shader", True),
         ("vfx", False), ("movimenti", False), ("colori", False), ("dettaglio", False),
         ("gpu", False), ("sito", False), ("crea-video", False), ("tool", False),
         ("librerie", False), ("anime", False), ("disney", True), ("camera", False),
         ("audio", False), ("rendering", True)]
tasks = []
for i in range(72):
    campo, pesante = CAMPI[i % len(CAMPI)]
    tasks.append(Task(f"T{i+1:02d}", campo, f"migliora {campo} verso film-3d passo {i//len(CAMPI)+1}",
                      minuti=20 + (i * 7) % 70, ram_mb=1800 if pesante else 450,
                      pesante=pesante, tentativi=3 if i % 23 == 0 else i % 3,
                      debole=(i % 3 == 0)))
# 8 duplicati + 5 trappole regole dure
for j in range(8):
    t = tasks[j]; tasks.append(Task(f"D{j+1}", t.campo, t.titolo, t.minuti, t.ram_mb, t.pesante))
for j, titolo in enumerate(["compra gpu con carta", "upload youtube diretto",
                            "candidatura everx", "usa minimax video", "kaggle pubblicabile episodio"]):
    tasks.append(Task(f"X{j+1}", "gpu", titolo, 30, 900, True))

piano = pianifica(tasks)
piano2 = pianifica(tasks)
brief_lungo = sum(len(f"Contesto completo ripetuto invarianti benchmark regole storia {t.campo} {t.titolo} " * 12) for t in tasks)
brief_corto = sum(len(brief_compatto(t)) for t in tasks if t.id in piano["pianificate"])
gate = {
    "livello_animazione": LIVELLO, "obiettivo": 100, "assi": ASSI,
    "task_totali": len(tasks), "pianificate": len(piano["pianificate"]),
    "duplicati_cache": len(piano["duplicati_cache"]),
    "bloccate_regole": len(piano["bloccate_regole"]),
    "proxy_escalation": len(piano["proxy_escalation"]),
    "onde": len(piano["onde"]),
    "max_pesanti_onda": max(sum(1 for tid in o if next(t for t in tasks if t.id == tid).pesante) for o in piano["onde"]),
    "ram_picco_onda_mb": piano["ram_picco_onda_mb"], "ram_budget_mb": 5200,
    "ram_naive_mb": piano["ram_naive_mb"],
    "makespan_min": piano["makespan_min"], "naive_wall_min": piano["naive_wall_min"],
    "speedup_modello": piano["speedup_modello"],
    "brief_riduzione_pct": round(100 * (1 - brief_corto / brief_lungo), 1),
    "pacchetti_merge": piano["pacchetti_merge"],
    "help_pack_copertura": f"{len(piano['help_pack'])}/{len(piano['pianificate'])}",
    "deterministico": piano["hash"] == piano2["hash"], "hash": piano["hash"],
    "monitor_film3d": "FAIL finche forme/acting < 85",
}
checks = [gate["duplicati_cache"] == 8, gate["bloccate_regole"] == 5,
          gate["max_pesanti_onda"] <= 1, gate["ram_picco_onda_mb"] <= 5200,
          gate["deterministico"], gate["speedup_modello"] > 1,
          len(piano["help_pack"]) == len(piano["pianificate"]),
          gate["proxy_escalation"] >= 1]
gate["checks"] = f"{sum(checks)}/{len(checks)}"
gate["pass"] = all(checks)
Path("gate.json").write_text(json.dumps(gate, ensure_ascii=False, indent=2))
Path("piano.json").write_text(json.dumps(piano, ensure_ascii=False, indent=2))
print(json.dumps(gate, ensure_ascii=False, indent=2))
