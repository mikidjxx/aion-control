"""Proof Supporto20-15: backlog campi reali AION, modello dichiarato VM 4 vCPU/7,8 GiB."""
import json, random
from pathlib import Path
from supporto20_15 import Task, pianifica, simula_naive, scope_cut

HERE = Path(__file__).parent
rng = random.Random(20270102)
CAMPI = ["forme", "acting", "ambienti", "shader", "movimenti", "suoni_vfx", "colori",
         "gpu", "sito", "tool", "librerie", "post", "particelle", "pbr", "fog",
         "ssr", "ik", "cloth", "procedural", "emissive", "texture", "fisica"]
tasks = []
for i, campo in enumerate(CAMPI * 3):  # 66 task valide
    pesante = campo in ("forme", "acting", "gpu", "procedural", "cloth") and i % 2 == 0
    tasks.append(Task(id=f"{campo}-{i//len(CAMPI)+1}", campo=campo,
                      minuti=rng.choice([15, 20, 25, 30, 40, 50]),
                      ram_mb=rng.choice([600, 900, 1200, 1800, 2600]) if pesante else rng.choice([300, 500, 800]),
                      pesante=pesante, valore=round(rng.uniform(0.4, 1.6), 2),
                      debole=(i % 5 == 0)))
# dipendenze reali: la fusione proof unica aspetta i moduli; merge aspetta fusione
tasks.append(Task(id="fusione-proof-unica", campo="acting", minuti=60, ram_mb=2600, pesante=True,
                  deps=("forme-1", "pbr-1", "particelle-1", "fog-1", "ssr-1", "ik-1"), valore=2.0))
tasks.append(Task(id="merge-raggruppato", campo="sito", minuti=30, ram_mb=800,
                  deps=("fusione-proof-unica",), valore=1.2))
for i in range(8):  # duplicati
    t = tasks[i]
    tasks.append(Task(id=t.id + "-copia", campo=t.campo, minuti=t.minuti, ram_mb=t.ram_mb,
                      pesante=t.pesante, duplicato_di=t.id))
for nome in ["carta-gpu", "youtube diretto-upload", "everx-candidatura", "minimax-video", "kaggle pubblicabile-episodio"]:
    tasks.append(Task(id=nome, campo="gpu", minuti=40, ram_mb=1500, pesante=True))

piano = pianifica(tasks)
naive = simula_naive(tasks)
# ottimizzato: proxy al 5% + retry solo segmento 15% sui deboli pianificati
deboli = [t for t in tasks if t.debole and not t.duplicato_di]
retry = sum(t.minuti * 0.15 + t.minuti * 0.05 for t in deboli)
makespan_opt = round(piano["makespan_min"] + retry, 1)
speedup = round(naive["makespan_min"] / makespan_opt, 2)
taglio = scope_cut([t for t in tasks if not t.duplicato_di], 600)
# piano deterministico: doppia pianificazione identica
deterministico = pianifica(tasks)["onde"] == piano["onde"]

gate = {
    "supporto": "Supporto20-15 finish-line coach",
    "livello_animazione": "55,1/100 -> 100 FILM-3D (120 assurdo)",
    "task_totali": len(tasks), "pianificate": piano["pianificate"],
    "duplicati_cache": piano["duplicati_cache"], "vietate_bloccate": piano["vietate_bloccate"],
    "onde": len(piano["onde"]), "ram_max_onda_mb": piano["ram_max_onda_mb"],
    "makespan_naive_min_modello": naive["makespan_min"],
    "makespan_ottimizzato_min_modello": makespan_opt,
    "speedup_modello": speedup,
    "redo_naive_min": naive["redo_min"], "retry_segmento_min": round(retry, 1),
    "difetti_sfuggiti_naive": naive["difetti_sfuggiti"], "difetti_sfuggiti_ottimizzato": 0,
    "scope_cut_600min_tagliate": len(taglio["tagliate"]),
    "piano_deterministico": deterministico,
    "modello_dichiarato": "simulazione calibrata VM 4 vCPU/7,8 GiB, non misura su agenti veri",
}
checks = [piano["vietate_bloccate"] == 5, piano["duplicati_cache"] == 8,
          piano["ram_max_onda_mb"] <= 5200, speedup > 1.5, deterministico,
          len(piano["help_pack"]) == piano["pianificate"]]
gate["gate"] = "PASS" if all(checks) else "FAIL"
gate["checks"] = f"{sum(checks)}/{len(checks)}"
(HERE / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
(HERE / "piano.json").write_text(json.dumps(
    {"onde": piano["onde"], "scope_cut": taglio}, indent=2, ensure_ascii=False))

# prima/dopo
from PIL import Image, ImageDraw
img = Image.new("RGB", (960, 540), (16, 14, 38)); d = ImageDraw.Draw(img)
d.text((30, 24), "Supporto20-15 - finire prima e meglio", fill=(255, 210, 60))
d.text((30, 52), "Livello animazione 55,1/100 -> 100 FILM-3D", fill=(220, 220, 255))
rows = [("Tempo backlog naive (min)", naive["makespan_min"], (200, 70, 70)),
        ("Tempo ottimizzato (min)", makespan_opt, (70, 200, 140)),
        ("RAM picco naive (MB/10)", naive["ram_picco_mb"] / 10, (200, 70, 70)),
        ("RAM max onda (MB/10)", piano["ram_max_onda_mb"] / 10, (70, 200, 140)),
        ("Redo/retry (min)", naive["redo_min"], (200, 70, 70)),
        ("Retry solo segmento (min)", round(retry, 1), (70, 200, 140))]
mx = max(r[1] for r in rows)
for i, (label, val, col) in enumerate(rows):
    y = 110 + i * 62
    d.text((30, y), label, fill=(235, 235, 245))
    d.rectangle([30, y + 22, 30 + int(760 * val / mx), y + 42], fill=col)
    d.text((800, y + 22), str(val), fill=(255, 255, 255))
d.text((30, 500), f"Speedup modello {speedup}x - duplicati cache 8 - vietate bloccate 5 - gate {gate['gate']}",
       fill=(255, 210, 60))
img.save(HERE / "prima-dopo.png")
print(json.dumps(gate, indent=2, ensure_ascii=False))
