"""Proof SupportoAvanzato1: backlog realistico campi attivi AION.
Modello dichiarato: naive = tutto in parallelo con thrash oltre RAM fisica;
ottimizzato = onde anti-contesa del modulo. Non e' un render."""
import json, hashlib
from supporto_avanzato1 import Task, pianifica, retry_decisione, FAMIGLIE_64

CAMPI = [("Grafica3D", "forme", True), ("Acting", "acting", True),
         ("Dettagli", "dettaglio", False), ("Shader", "shader", True),
         ("Ambienti", "ambienti", False), ("VFX", "movimenti", False),
         ("Suoni", "suoni", False), ("Colori", "colori", False),
         ("GPU", "gpu", False), ("Sito", "sito", False),
         ("Tool", "tool", False), ("CreaVideo", "crea-video", False),
         ("Librerie", "dettaglio", False), ("Disney", "forme", True),
         ("Anime", "shader", False), ("Motore", "movimenti", False)]
tasks = []
for i in range(48):
    campo, asse, pesante = CAMPI[i % len(CAMPI)]
    tasks.append(Task(nome=f"{campo}{i//len(CAMPI)+1}-{i}", campo=campo, asse_debole=asse,
                      pesante=pesante, cpu_min=20 + (i % 5) * 15,
                      ram_mb=2400 if pesante else 600, valore=4 + (i % 7),
                      testo=f"lavoro {campo} variante {i}"))
# 6 duplicati esatti + 4 trappole regole dure
for j in range(6):
    t = tasks[j]
    tasks.append(Task(nome=f"Dup{j}", campo=t.campo, asse_debole=t.asse_debole, testo=t.testo))
for nome in ["Usa carta per GPU", "YouTube diretto upload", "EverX candidatura", "MiniMax hero"]:
    tasks.append(Task(nome=nome, campo="GPU", asse_debole="gpu", testo=nome))

piano = pianifica(tasks)
piano2 = pianifica(tasks)
det = lambda p: hashlib.sha256(json.dumps(
    {k: p[k] for k in ("pianificate", "onde", "gruppi_merge")}, sort_keys=True).encode()).hexdigest()[:16]

# modello tempo: naive processor-sharing con thrash x0.35 se RAM richiesta > 7800MB
cpu_tot = sum(t.cpu_min for t in tasks)
ram_naive = sum(t.ram_mb for t in tasks)
naive_min = cpu_tot / 4 * (1 / 0.35 if ram_naive > 7800 else 1)
onde_min = sum(max((next(t.cpu_min for t in tasks if t.nome == n) for n in onda), default=0)
               for onda in piano["onde"])
brief_chars = sum(len(b) for b in piano["brief"].values())
contesto_naive = len(piano["pianificate"]) * 4200  # registro intero ripetuto, modello dichiarato

gate = {
    "task_totali": len(tasks), "pianificate": len(piano["pianificate"]),
    "duplicati_rimossi": len(piano["duplicati_rimossi"]),
    "bloccate_regole": len(piano["bloccate_regole"]),
    "onde": len(piano["onde"]), "max_pesanti_per_onda": piano["max_pesanti_per_onda"],
    "picco_ram_onda_mb": piano["picco_ram_onda_mb"], "budget_ram_mb": 5200,
    "tempo_naive_min_modello": round(naive_min, 1),
    "tempo_onde_min_modello": round(onde_min, 1),
    "speedup_modello": round(naive_min / onde_min, 2),
    "brief_chars_totale": brief_chars,
    "contesto_naive_chars_modello": contesto_naive,
    "contesto_riduzione_pct": round(100 * (1 - brief_chars / contesto_naive), 1),
    "approvazioni_mirko": piano["approvazioni_mirko"],
    "somma_famiglie_64": sum(FAMIGLIE_64.values()),
    "retry_ok": [retry_decisione(1, False), retry_decisione(3, False), retry_decisione(1, True)],
    "deterministico": det(piano) == det(piano2), "piano_hash": det(piano),
    "helper_copertura": f"{len(piano['helper_assegnati'])}/{len(piano['pianificate'])}",
}
checks = {
    "duplicati_6": gate["duplicati_rimossi"] == 6,
    "bloccate_4": gate["bloccate_regole"] == 4,
    "max_1_pesante": gate["max_pesanti_per_onda"] <= 1,
    "ram_entro_budget": gate["picco_ram_onda_mb"] <= 5200,
    "speedup_gt_1": gate["speedup_modello"] > 1,
    "contesto_ridotto": gate["contesto_riduzione_pct"] > 50,
    "famiglie_64": gate["somma_famiglie_64"] == 64,
    "deterministico": gate["deterministico"],
    "retry_corretto": gate["retry_ok"] == ["retry_solo_segmento_bocciato", "escalation_mirko", "consegna"],
}
gate["checks"] = checks
gate["gate"] = "PASS" if all(checks.values()) else "FAIL"
json.dump(gate, open("gate.json", "w"), indent=2, ensure_ascii=False)
json.dump({k: piano[k] for k in ("pianificate", "onde", "gruppi_merge", "helper_assegnati")},
          open("piano.json", "w"), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))

# prima/dopo PNG
from PIL import Image, ImageDraw
W, H = 1080, 620
img = Image.new("RGB", (W, H), (16, 14, 38)); d = ImageDraw.Draw(img)
d.text((30, 20), "AION SupportoAvanzato1 — supporto a tutte le task", fill=(255, 210, 60))
d.text((30, 55), f"Livello animazione 55.1/100 -> obiettivo FILM-3D 100 (barra crescita)", fill=(200, 200, 230))
barre = [("Tempo backlog naive (min)", naive_min, (220, 80, 80)),
         ("Tempo onde supporto (min)", onde_min, (80, 220, 140)),
         ("Picco RAM naive MB/10", ram_naive / 10, (220, 80, 80)),
         ("Picco RAM onda MB/10", gate["picco_ram_onda_mb"] / 10, (80, 220, 140))]
mx = max(v for _, v, _ in barre); y = 120
for nome, v, col in barre:
    d.text((30, y), nome, fill=(230, 230, 240))
    d.rectangle([30, y + 22, 30 + int(950 * v / mx), y + 48], fill=col)
    d.text((40 + int(950 * v / mx), y + 26), f"{v:.0f}", fill=(255, 255, 255)); y += 85
d.text((30, y + 10), f"Duplicati rimossi {gate['duplicati_rimossi']}  Bloccate regole {gate['bloccate_regole']}  "
       f"Onde {gate['onde']}  Approvazioni Mirko {gate['approvazioni_mirko']}", fill=(200, 230, 200))
d.text((30, y + 40), f"Speedup modello {gate['speedup_modello']}x  Contesto -{gate['contesto_riduzione_pct']}%  "
       f"Gate {gate['gate']}  (modello dichiarato, non render)", fill=(255, 210, 60))
img.save("prima-dopo.png")
print("prima-dopo.png salvata")
