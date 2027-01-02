"""Proof OttimizzaAgenti4: backlog reale campi AION + audit consegne."""
import json
import os
import time
from pathlib import Path

from PIL import Image, ImageDraw

from ottimizza_agenti4 import Task, brief_compattato, pianifica, retry_mirato

QUI = Path(__file__).parent
YOUR = QUI.parent

CONTESTO_LUNGO = ("Storia completa motore, merge precedenti, benchmark, "
                  "licenze, quota, login rinviati, canali social, logo, "
                  "serie Orbit, arena, pattern, librerie. " * 12)

CAMPI = [
    ("grafica3d", "sculpt teste e mani su GLB v004", 25),
    ("grafica3d", "shell fur criniera naturale", 22),
    ("vfx", "VFX volumetrici ruggito morso", 18),
    ("rendering", "render arena camera vicina picchi", 30),
    ("applicazioni3d", "LOD Draco su arena v004", 8),
    ("dettagli", "micro-dettaglio materiali in scena", 12),
    ("gpu-alt", "TileReuse dirty sotto 25%", 10),
    ("tool", "installa 3 tool mancanti gruppo B", 9),
    ("librerie", "ricette pattern applicate in Godot", 11),
    ("sito", "fix caption e touch mobile", 7),
    ("audio", "cue sync -14 LUFS ogni proof", 6),
    ("acting", "acting facciale shapekey controfase", 20),
    ("camera", "camera margini soggetti grandi", 9),
    ("anime", "cel ink in shader Godot", 13),
    ("disney-replica", "groom strand su GLB v004", 16),
    ("motore", "shot compiler nodi reali DAG", 10),
]
tasks = [Task(c, o, "arena v004", CONTESTO_LUNGO, minuti_stimati=m)
         for c, o, m in CAMPI]
# Duplicati realistici (stesso lavoro chiesto due volte con parole diverse
# solo punteggiatura/case: la dedup li intercetta) + vietate + dipendenza.
tasks += [
    Task("grafica3d", "Sculpt teste e mani su GLB v004!", "Arena v004",
         CONTESTO_LUNGO, minuti_stimati=25),
    Task("tool", "Installa 3 tool mancanti gruppo B.", "arena v004",
         CONTESTO_LUNGO, minuti_stimati=9),
    Task("gpu-alt", "attiva carta di credito per GPU cloud", "", "", 5),
    Task("sito", "YouTube diretto upload automatico", "", "", 5),
    Task("rendering", "render finale dopo sculpt", "arena v004",
         CONTESTO_LUNGO, dipende_da=(tasks[0].chiave,), minuti_stimati=28),
]

t0 = time.perf_counter()
piano = pianifica(tasks, carico_per_core=5.1)  # load reale misurato ~20/4
piano2 = pianifica(tasks, carico_per_core=5.1)
tempo_piano_s = time.perf_counter() - t0
deterministico = json.dumps(piano, sort_keys=True) == json.dumps(piano2, sort_keys=True)

brief_naive = sum(len(t.obiettivo) + len(t.contesto) + 400 for t in tasks)
brief_ott = sum(len(b["brief"]) for onda in piano["onde"] for b in onda)
pesanti_per_onda = [sum(1 for b in onda if b["pesante"]) for onda in piano["onde"]]

# Audit reale consegne agenti: cartelle aion-* con gate/report presenti?
cartelle = [p for p in YOUR.iterdir() if p.is_dir() and p.name.startswith("aion-")]
con_gate = con_report = 0
for p in cartelle:
    nomi = {f.name.lower() for f in p.iterdir() if f.is_file()}
    con_gate += any("gate" in n and n.endswith(".json") for n in nomi)
    con_report += any(n.endswith(".md") for n in nomi)

retry = [retry_mirato({"pass": False, "asse_debole": "dettaglio"}, i)
         for i in range(4)]

gate = {
    "task_totali": len(tasks),
    "onde": len(piano["onde"]),
    "duplicati_rimossi": len(piano["duplicati_rimossi"]),
    "bloccate_regole": len(piano["bloccate_regole"]),
    "max_pesanti_per_onda": max(pesanti_per_onda),
    "brief_caratteri_naive": brief_naive,
    "brief_caratteri_ottimizzati": brief_ott,
    "brief_risparmio_pct": round(100 * (1 - brief_ott / brief_naive), 1),
    "minuti_naive": piano["minuti_naive"],
    "minuti_piano_modello": piano["minuti_piano_modello"],
    "speedup_modello": round(piano["minuti_naive"] / piano["minuti_piano_modello"], 2),
    "deterministico": deterministico,
    "tempo_pianificazione_s": round(tempo_piano_s, 4),
    "audit_cartelle_agente": len(cartelle),
    "audit_con_gate_json": con_gate,
    "audit_con_report_md": con_report,
    "retry_mirato": retry,
    "pass": bool(deterministico and max(pesanti_per_onda) <= 1
                 and len(piano["duplicati_rimossi"]) == 2
                 and len(piano["bloccate_regole"]) == 2
                 and brief_ott < brief_naive * 0.5
                 and retry[-1]["azione"] == "escalation_mirko"),
}
(QUI / "gate.json").write_text(json.dumps(gate, indent=1, ensure_ascii=False))
(QUI / "piano.json").write_text(json.dumps(piano, indent=1, ensure_ascii=False))

# Prima/dopo semplice e leggibile
img = Image.new("RGB", (900, 520), (16, 14, 38))
d = ImageDraw.Draw(img)
d.text((30, 20), "OttimizzaAgenti4 — aiutare gli altri agenti", fill=(255, 210, 60))
righe = [
    ("Minuti backlog naive", piano["minuti_naive"], (230, 90, 90)),
    ("Minuti piano a onde (modello)", piano["minuti_piano_modello"], (90, 220, 160)),
    ("Brief caratteri naive /100", brief_naive / 100, (230, 90, 90)),
    ("Brief compattati /100", brief_ott / 100, (90, 220, 160)),
]
y = 80
maxv = max(r[1] for r in righe)
for nome, val, col in righe:
    d.text((30, y), f"{nome}: {val:.0f}", fill=(240, 240, 255))
    d.rectangle([30, y + 22, 30 + int(820 * val / maxv), y + 44], fill=col)
    y += 78
d.text((30, y + 6),
       f"Duplicati rimossi {len(piano['duplicati_rimossi'])} · vietate bloccate "
       f"{len(piano['bloccate_regole'])} · max 1 pesante/onda · "
       f"audit {len(cartelle)} cartelle agente",
       fill=(200, 200, 230))
img.save(QUI / "prima-dopo.png")
print(json.dumps(gate, indent=1, ensure_ascii=False))
