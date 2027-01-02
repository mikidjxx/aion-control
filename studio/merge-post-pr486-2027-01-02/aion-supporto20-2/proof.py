"""Proof Supporto20-2: backlog campi reali AION, modello dichiarato VM 4vCPU/7.8GiB."""
import json, hashlib
from supporto20_2 import pianifica, ASSI
from PIL import Image, ImageDraw

CAMPI = [("forme","grafica3d"),("ambienti","shader"),("acting","qualita"),("suoni_vfx","vfx"),
         ("movimenti","fisica"),("shader","pbr"),("colori","post")]
task = []
for i in range(70):
    asse, campo = CAMPI[i % 7]
    task.append({"titolo": f"{campo} task {i}", "campo": campo, "asse": asse,
                 "minuti": 20 + (i * 7) % 50, "ram_mb": 2200 if i % 5 == 0 else 600 + (i * 130) % 800})
for i in range(8): task.append(dict(task[i]))  # duplicati
for v in ["pagare con carta gpu", "youtube diretto upload", "everx candidatura",
          "minimax hero", "kaggle pubblicabile episodio"]:
    task.append({"titolo": v, "campo": "trappola", "asse": "forme", "minuti": 30, "ram_mb": 800})

p1, p2 = pianifica(task), pianifica(task)
deterministico = hashlib.sha256(json.dumps(p1, sort_keys=True).encode()).hexdigest() == \
                 hashlib.sha256(json.dumps(p2, sort_keys=True).encode()).hexdigest()
# modello tempo: naive tutto insieme thrash swap x0.35 oltre RAM fisica; onde = somma max onda
minuti = {t["titolo"]: t["minuti"] for t in task}
tempo_onde = sum(max(minuti[t] for t in onda) for onda in p1["onde"])
tempo_naive = sum(t["minuti"] for t in task[:70]) / 0.35 / 4  # 4 core ma thrash
ram_naive = sum(t["ram_mb"] for t in task[:70])

gate = {"pianificate": p1["pianificate"], "duplicati_cache": p1["duplicati_cache"],
        "bloccate_regole": p1["bloccate_regole"], "onde": p1["n_onde"],
        "ram_max_onda_mb": p1["ram_max_onda_mb"], "ram_naive_mb": ram_naive,
        "max_pesanti_onda": p1["max_pesanti_onda"], "help_pack": len(p1["help_pack"]),
        "gruppi_merge": p1["gruppi_merge"], "deterministico": deterministico,
        "tempo_modello_onde_min": round(tempo_onde,1), "tempo_modello_naive_min": round(tempo_naive,1),
        "speedup_modello": round(tempo_naive/tempo_onde,2), "livello_animazione": 55.1}
gate["pass"] = (p1["pianificate"] == 70 and p1["duplicati_cache"] == 8 and p1["bloccate_regole"] == 5
                and p1["ram_max_onda_mb"] <= 5200 and p1["max_pesanti_onda"] <= 1
                and len(p1["help_pack"]) == 70 and deterministico)
json.dump(gate, open("gate.json","w"), indent=1)
json.dump(p1, open("piano.json","w"), indent=1)

img = Image.new("RGB",(1080,640),(18,14,38)); d = ImageDraw.Draw(img)
d.text((40,30),"Supporto20-2: finire prima e meglio",fill=(255,210,60))
d.text((40,70),f"Livello animazione 55.1/100 -> film-3D 100 (120 assurdo)",fill=(240,240,255))
y=130
for asse,score in sorted(ASSI.items(),key=lambda kv:kv[1]):
    d.text((40,y),f"{asse:12s} {score}",fill=(200,200,230))
    d.rectangle([240,y,240+score*6,y+18],fill=(120,80,220))
    d.rectangle([240+85*6,y,242+85*6,y+18],fill=(255,90,90)); y+=34
d.text((40,y+16),f"Prima: tutto insieme RAM {ram_naive} MB thrash/OOM, duplicati rifatti",fill=(255,150,150))
d.text((40,y+48),f"Dopo: {p1['n_onde']} onde max1 pesante RAM {p1['ram_max_onda_mb']} MB, duplicati cache {p1['duplicati_cache']}, vietate bloccate {p1['bloccate_regole']}",fill=(150,255,170))
d.text((40,y+80),f"Speedup modello {gate['speedup_modello']}x (da rimisurare su coda reale) - gate {'PASS' if gate['pass'] else 'FAIL'}",fill=(240,240,255))
img.save("prima-dopo.png")
print(json.dumps(gate, indent=1))
