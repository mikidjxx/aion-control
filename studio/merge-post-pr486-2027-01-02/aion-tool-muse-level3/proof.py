#!/usr/bin/env python3
"""Proof ToolMuseLevel3: strumenti veri su dati AION veri, gate misurato."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tool_muse_level3 import RegistroTool, MemoriaBM25, pianifica, Checkpoint

QUI = os.path.dirname(os.path.abspath(__file__))
YOUR = os.path.dirname(QUI)

# Tool reali AION registrati con schema (come function-calling)
reg = RegistroTool()
reg.registra("gate_pixel", "Gate monitor Mecha Cat: saturazione/dettaglio/contrasto",
    {"required": ["saturazione", "dettaglio", "contrasto"],
     "properties": {c: {"type": "number", "minimum": 0, "maximum": 1}
                    for c in ("saturazione", "dettaglio", "contrasto")}},
    lambda saturazione, dettaglio, contrasto: dict(
        saturazione=saturazione >= 0.30, dettaglio=dettaglio >= 0.025,
        contrasto=contrasto >= 0.14))
reg.registra("barra_crescita", "Livello animazione pesato 0-120",
    {"required": ["assi"], "properties": {"assi": {"type": "object"}}},
    lambda assi: round(sum(assi.values()) / len(assi), 1))
reg.registra("render_shot", "Render shot arena (pesante, 1 alla volta)",
    {"required": ["shot", "fps"],
     "properties": {"shot": {"type": "integer", "minimum": 1, "maximum": 8},
                    "fps": {"type": "integer", "enum": [12, 24, 30]}}},
    lambda shot, fps: f"shot{shot}@{fps}fps accodato", pesante=True)

chiamate_ok = [reg.chiama("gate_pixel", dict(saturazione=0.477, dettaglio=0.055, contrasto=0.20)),
               reg.chiama("barra_crescita", dict(assi=dict(forme=45, acting=52, colori=74))),
               reg.chiama("render_shot", dict(shot=4, fps=24))]
chiamate_ko = [reg.chiama("gate_pixel", dict(saturazione=2.0, dettaglio=0.05)),          # fuori range + manca campo
               reg.chiama("render_shot", dict(shot=99, fps=60)),                        # fuori max + enum
               reg.chiama("tool_inventato", {}),                                         # sconosciuto
               reg.chiama("gate_pixel", dict(saturazione="alta", dettaglio=0.05, contrasto=0.2, extra=1))]

# Memoria BM25 su report AION veri
mem = MemoriaBM25(); n_doc = mem.indicizza(YOUR)
ricerche = {q: mem.cerca(q, k=3) for q in
            ("sculpt strand criniera shell fur", "camera arena shotlist parallasse",
             "gate benchmark saturazione dettaglio contrasto")}

# Pianificatore DAG su backlog campi reali + trappole
campi = ["grafica sculpt", "acting shapekey", "shader materiali", "ambienti profondita",
         "vfx poteri", "suoni loudnorm", "colori lut64", "sito crea video",
         "tool filtri", "librerie pattern", "anime cel", "disney replica",
         "gpu replace tile", "render prospettive", "dettagli grafica"]
task = [dict(id=f"t{i}", titolo=c, pesante=i % 4 == 0,
             dipende=[f"t{i-3}"] if i >= 3 else []) for i, c in enumerate(campi)]
task += [dict(id="x1", titolo="paga con carta il render", pesante=False, dipende=[]),
         dict(id="x2", titolo="youtube diretto upload", pesante=False, dipende=[]),
         dict(id="x3", titolo="everxcloud candidatura", pesante=False, dipende=[])]
piano = pianifica(task)
max_pesanti_onda = max(sum(1 for i in onda if i.startswith("t") and int(i[1:]) % 4 == 0)
                       for onda in piano["onde"])

# Checkpoint/resume: segna meta', ricarica da disco, continua
cp_path = os.path.join(QUI, "checkpoint.json")
if os.path.exists(cp_path): os.remove(cp_path)
cp = Checkpoint(cp_path)
for tid in piano["onde"][0]: cp.segna(tid, "ok")
hash_meta = cp.stato["hash"]
cp2 = Checkpoint(cp_path); stato = cp2.riprendi()
resume_ok = stato["hash"] == hash_meta and stato["fatte"] == piano["onde"][0]

gate = dict(
    tool_registrati=len(reg.tool),
    chiamate_valide_ok=sum(1 for c in chiamate_ok if c["ok"]),
    chiamate_invalide_bloccate=sum(1 for c in chiamate_ko if not c["ok"]),
    documenti_memoria=n_doc,
    ricerche_con_risultati=sum(1 for r in ricerche.values() if r),
    task_pianificate=piano["pianificate"], task_bloccate=len(piano["bloccate"]),
    onde=len(piano["onde"]), max_pesanti_per_onda=max_pesanti_onda,
    gruppi_merge=piano["gruppi_merge"], checkpoint_resume=resume_ok,
    livello_barra=chiamate_ok[1]["risultato"])
gate["pass"] = (gate["chiamate_valide_ok"] == 3 and gate["chiamate_invalide_bloccate"] == 4
                and gate["ricerche_con_risultati"] == 3 and gate["task_bloccate"] == 3
                and max_pesanti_onda <= 1 and resume_ok and n_doc > 50)
json.dump(dict(gate=gate, ricerche=ricerche, piano=piano,
               errori_esempio=chiamate_ko[0]["errori"]),
          open(os.path.join(QUI, "gate.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(gate, indent=1, ensure_ascii=False))
for q, r in ricerche.items(): print(q, "->", r[:2])
