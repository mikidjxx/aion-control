"""Proof OttimizzaAgenti10: backlog realistico dai campi attivi AION."""
import json, random, time
from pathlib import Path
from ottimizza_agenti import ottimizza

HERE = Path(__file__).parent
rng = random.Random(20270102)
CAMPI = [
    ("grafica3d", "sculpt teste mani shell fur", "pesante"),
    ("effetti", "vfx volumetrici ruggito morso", "medio"),
    ("applicazioni3d", "lod draco mesh glb", "leggero"),
    ("rendering", "cache plate dirty tile lut64", "pesante"),
    ("dettagli", "microtexture materiali dettaglio", "medio"),
    ("gpu_replace", "temporal vault adaptive sample", "medio"),
    ("anime", "cel ink speed lines xsheets", "leggero"),
    ("disney_replica", "nodi compositing groom sculpt", "medio"),
    ("motore", "governor shot compiler cache", "leggero"),
    ("tool", "installa tool licenza commerciale", "leggero"),
    ("librerie", "pattern layout ricette precisione64", "leggero"),
    ("sito", "fix caption touch sicurezza", "leggero"),
]
ASSI = ["dettaglio", "forme", "acting", "shader", "ambienti", "camera", "suoni", "vfx"]

tasks = []
for i in range(48):
    campo, titolo, peso = CAMPI[i % len(CAMPI)]
    tasks.append({
        "id": f"T{i+1:02d}", "campo": campo,
        "titolo": f"{titolo} variante {i//len(CAMPI)+1}",
        "peso": peso,
        "cpu_min": rng.choice([6, 9, 12, 18, 25]) if peso != "pesante" else rng.choice([30, 40, 55]),
        "cpu_core": {"pesante": 2.4, "medio": 1.2, "leggero": 0.6}[peso],
        "ram_mb": {"pesante": 2600, "medio": 1200, "leggero": 450}[peso],
        "valore": rng.randint(4, 10),
        "score": {a: rng.randint(25, 85) for a in ASSI},
        "input_hash": f"plate-{i % 9}",          # input condivisi -> cache
        "output": f"proof-{campo}.png",          # conflitti output voluti
        "requisiti": ["prima/dopo", "gate"],
        "dipende_da": [f"T{i-11:02d}"] if i >= 36 and i % 4 == 0 else [],
    })
# 8 duplicati semantici (stesso lavoro, parole riordinate)
for j in range(8):
    d = dict(tasks[j]); d["id"] = f"D{j+1}"
    d["titolo"] = " ".join(reversed(tasks[j]["titolo"].split()))
    tasks.append(d)
# 5 vietate dalle regole dure Mirko
for j, titolo in enumerate(["attiva carta per gpu cloud", "youtube diretto upload automatico",
                            "candidatura everx design partner", "minimax hero video",
                            "kaggle pubblicabile episodio"]):
    tasks.append({"id": f"X{j+1}", "campo": "gpu_replace", "titolo": titolo,
                  "peso": "medio", "cpu_min": 15, "cpu_core": 1.2, "ram_mb": 1200,
                  "valore": 9, "score": {a: 50 for a in ASSI},
                  "input_hash": "plate-0", "output": f"vietata-{j}.png", "requisiti": []})

t0 = time.perf_counter()
r1 = ottimizza(tasks)
r2 = ottimizza(tasks)  # determinismo
runtime = time.perf_counter() - t0

gate = {
    "input_task": r1["input"],
    "vietate_bloccate": len(r1["bloccate_regole"]),
    "duplicati_rimossi": len(r1["duplicati_rimossi"]),
    "pianificati": r1["pianificati"],
    "completati": r1["ottimizzato"]["completati"],
    "bloccati_dipendenze": r1["ottimizzato"]["bloccati"],
    "helper_copertura_deboli": f"{r1['helper_assegnati']}/{r1['deboli_totali']}",
    "riduzione_brief_pct": r1["riduzione_brief_pct"],
    "makespan_naive_min": r1["naive"]["makespan_min"],
    "makespan_ottimizzato_min": r1["ottimizzato"]["makespan_min"],
    "speedup_makespan": r1["speedup_makespan"],
    "peak_ram_naive_mb": r1["naive"]["peak_ram_mb"],
    "peak_ram_ottimizzato_mb": r1["ottimizzato"]["peak_ram_mb"],
    "peak_heavy_concorrenti": r1["ottimizzato"]["peak_heavy"],
    "conflitti_output_risolti": r1["conflitti_output_risolti"],
    "deterministico": r1["piano_hash"] == r2["piano_hash"],
    "piano_hash": r1["piano_hash"],
    "runtime_2_run_s": round(runtime, 4),
}
gate["PASS"] = bool(
    gate["vietate_bloccate"] == 5 and gate["duplicati_rimossi"] == 8
    and gate["completati"] == gate["pianificati"] == 48
    and gate["peak_ram_ottimizzato_mb"] <= 5200 and gate["peak_heavy_concorrenti"] <= 1
    and gate["riduzione_brief_pct"] >= 50 and gate["speedup_makespan"] >= 1.3
    and gate["deterministico"])
(HERE / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
(HERE / "piano.json").write_text(json.dumps(
    {k: r1[k] for k in ("bloccate_regole", "duplicati_rimossi", "timeline", "esempio_help_pack")},
    indent=2, ensure_ascii=False))
print(json.dumps(gate, indent=2, ensure_ascii=False))

# Prima/dopo visivo
from PIL import Image, ImageDraw
W, H = 1080, 640
img = Image.new("RGB", (W, H), (16, 14, 38)); d = ImageDraw.Draw(img)
d.text((40, 30), "OTTIMIZZA AGENTI 10 - supporto agli altri agenti", fill=(255, 210, 60))
def barra(y, label, val, vmax, colore, testo):
    d.text((40, y), label, fill=(235, 235, 245))
    larg = int(950 * min(val / vmax, 1))
    d.rectangle([40, y + 28, 40 + larg, y + 62], fill=colore)
    if larg > 420:
        d.text((50, y + 36), testo, fill=(10, 10, 20))
    else:
        d.text((50 + larg, y + 36), testo, fill=(235, 235, 245))
barra(90, "Makespan naive (tutti insieme, duplicati+vietate, swap)",
      gate["makespan_naive_min"], gate["makespan_naive_min"], (230, 90, 90),
      f"{gate['makespan_naive_min']} min  peak RAM {gate['peak_ram_naive_mb']} MB")
barra(200, "Makespan ottimizzato (dedup, helper, budget, cache)",
      gate["makespan_ottimizzato_min"], gate["makespan_naive_min"], (90, 220, 160),
      f"{gate['makespan_ottimizzato_min']} min  speedup {gate['speedup_makespan']}x  peak RAM {gate['peak_ram_ottimizzato_mb']} MB")
barra(310, "Brief agli agenti: contesto ripetuto -> help pack compatto",
      100 - gate["riduzione_brief_pct"], 100, (120, 180, 255),
      f"-{gate['riduzione_brief_pct']}% caratteri")
d.text((40, 440), f"Task {gate['input_task']} -> pianificati {gate['pianificati']}  "
                  f"duplicati rimossi {gate['duplicati_rimossi']}  vietate bloccate {gate['vietate_bloccate']}",
       fill=(235, 235, 245))
d.text((40, 480), f"Helper asse debole {gate['helper_copertura_deboli']}  pesanti concorrenti max "
                  f"{gate['peak_heavy_concorrenti']}  conflitti output risolti {gate['conflitti_output_risolti']}",
       fill=(235, 235, 245))
d.text((40, 530), "Modello dichiarato: simulazione calibrata VM 4 vCPU/7,8GB, non render reale.",
       fill=(180, 180, 200))
d.text((40, 570), f"Gate {'PASS' if gate['PASS'] else 'FAIL'}  hash piano {gate['piano_hash']}",
       fill=(255, 210, 60))
img.save(HERE / "prima-dopo.png")
