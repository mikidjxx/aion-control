#!/usr/bin/env python3
"""Proof Supporto20-8: modello dichiarato VM 4 vCPU/7,8 GiB.
Baseline: tutto insieme / nuovi moduli a raffica, proof visibile invariata.
Dopo: stop-moduli sopra soglia, fusione prima, onde anti-contesa."""
import json, os
from PIL import Image, ImageDraw
from supporto20_8 import pianifica, backlog, LIVELLO, OBIETTIVO, RAM_BUDGET_MB

HERE = os.path.dirname(os.path.abspath(__file__))
task = backlog()
p1, p2 = pianifica(task), pianifica(backlog())
# modello tempo: naive thrash se RAM richiesta > budget; onde = max per onda
naive_ram = sum(t["ram_mb"] for t in task)
naive_min = sum(t["minuti"] for t in task) * (3.2 if naive_ram > RAM_BUDGET_MB else 1)
by_title = {t["titolo"]: t for t in task}
onde_min = sum(max(by_title[n]["minuti"] for n in o) for o in p1["onde"])
gate = {
 "stop_moduli_attivo": p1["stop_moduli"],
 "fusione_tra_prime_5": any("fusione" in n or "barra" in n for n in p1["prime_5"]),
 "duplicati_rimossi": p1["duplicati"] == 2,
 "vietate_bloccate": p1["bloccate"] == 5,
 "ram_entro_budget": p1["ram_max_onda"] <= RAM_BUDGET_MB,
 "max_1_pesante_onda": p1["pesanti_max_onda"] <= 1,
 "deterministico": p1["hash"] == p2["hash"],
 "speedup_modello_gt_2": naive_min / onde_min > 2,
}
ris = {"livello": LIVELLO, "obiettivo": OBIETTIVO, **p1,
       "naive_min_modello": round(naive_min), "onde_min_modello": onde_min,
       "speedup_modello": round(naive_min/onde_min, 2),
       "naive_ram_mb": naive_ram, "gate": gate,
       "gate_pass": all(gate.values())}
json.dump(ris, open(os.path.join(HERE,"gate.json"),"w"), indent=2, ensure_ascii=False)
json.dump(p1, open(os.path.join(HERE,"piano.json"),"w"), indent=2, ensure_ascii=False)

img = Image.new("RGB",(1080,640),(16,14,38)); d = ImageDraw.Draw(img)
d.text((40,30),"SUPPORTO20-8  finire prima e meglio",fill=(255,210,60))
d.text((40,70),f"barra animazione {LIVELLO}/100 -> film-3D {OBIETTIVO:.0f} (assurdo 120)",fill=(230,230,255))
d.rectangle([40,105,1040,140],outline=(120,110,200))
d.rectangle([40,105,40+int(1000*LIVELLO/120),140],fill=(255,170,40))
d.text((40,165),"PRIMA: moduli a raffica, proof visibile = stessa di prima",fill=(255,120,120))
d.text((40,200),f"  RAM richiesta {naive_ram} MB (thrash/OOM)  tempo modello {round(naive_min)} min",fill=(255,200,200))
d.text((40,245),"DOPO: stop nuovi moduli sopra soglia, fusione proof unica prima",fill=(140,255,170))
righe = [f"  pianificate {p1['pianificate']}  onde {len(p1['onde'])}  RAM max onda {p1['ram_max_onda']} MB",
         f"  duplicati {p1['duplicati']}  vietate bloccate {p1['bloccate']}  moduli rinviati {p1['rinviati_moduli']}",
         f"  tempo modello {onde_min} min  speedup {ris['speedup_modello']}x (da rimisurare)",
         f"  merge gruppi {p1['merge_gruppi']}  gate {'PASS' if ris['gate_pass'] else 'FAIL'}",
         "  prime task:"] + [f"   - {n}" for n in p1["prime_5"]]
for i,r in enumerate(righe):
    d.text((40,285+i*34),r,fill=(225,255,235))
img.save(os.path.join(HERE,"prima-dopo.png"))
print(json.dumps(ris,indent=2,ensure_ascii=False))
