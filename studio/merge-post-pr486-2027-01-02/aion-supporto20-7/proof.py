import json, os
from PIL import Image, ImageDraw
from supporto20_7 import Task, pianifica, RAM_BUDGET

HERE = os.path.dirname(os.path.abspath(__file__))
campi = ["forme","ambienti","acting","dettaglio","shader","movimenti","suoni_vfx","colori"]
tasks = []
for i in range(72):
    campo = campi[i % len(campi)]
    tasks.append(Task(f"{campo}-{i//len(campi)+1}", campo,
                      minuti=18 + (i * 7) % 55, ram_mb=900 + (i * 137) % 2600,
                      pesante=(i % 5 == 0)))
# dipendenze reali: acting dopo forme, dettaglio dopo shader
tasks[2] = Task(tasks[2].nome, tasks[2].campo, tasks[2].minuti, tasks[2].ram_mb, tasks[2].pesante, ("forme-1",))
for i in range(8):  # duplicati
    t = tasks[i]; tasks.append(Task(t.nome, t.campo, t.minuti, t.ram_mb, t.pesante))
for nome in ["pagare con carta gpu","youtube diretto upload","everx candidatura",
             "minimax hero","kaggle pubblicabile episodio"]:
    tasks.append(Task(nome, "forme", 30, 1000, True))
tasks.append(Task("debole-cronico", "acting", 40, 1500, True, tentativi=3))

piano = pianifica(tasks)
piano2 = pianifica(tasks)
# modello dichiarato: naive tutto insieme su VM 4 vCPU/7,8GiB -> thrash swap x3,2
minuti_naive = round(sum(t.minuti for t in tasks) * 3.2, 1)
ram_naive = sum(t.ram_mb for t in tasks)
speedup = round(minuti_naive / piano["minuti_piano"], 2)
brief_prima = len(tasks) * 4200
brief_dopo = sum(len(json.dumps(h)) for h in piano["help_pack"])
gate = {
 "pass": bool(piano["pianificate"] == 72 and len(piano["duplicati_cache"]) == 8
   and len(piano["bloccate_regole"]) == 5 and len(piano["escalation_mirko"]) == 1
   and piano["ram_max_onda"] <= RAM_BUDGET
   and all(o["pesanti"] <= 1 for o in piano["onde"])
   and piano["hash"] == piano2["hash"] and len(piano["help_pack"]) == 72),
 "livello_animazione": piano["livello"], "obiettivo_film3d": piano["obiettivo"],
 "pianificate": piano["pianificate"], "onde": len(piano["onde"]),
 "duplicati_cache": len(piano["duplicati_cache"]),
 "bloccate_regole": len(piano["bloccate_regole"]),
 "escalation_mirko": len(piano["escalation_mirko"]),
 "ram_max_onda_mb": piano["ram_max_onda"], "ram_naive_mb": ram_naive,
 "minuti_piano_modello": piano["minuti_piano"], "minuti_naive_modello": minuti_naive,
 "speedup_modello": speedup, "brief_riduzione_pct": round(100*(1-brief_dopo/brief_prima),1),
 "gruppi_merge": piano["gruppi_merge"], "hash_piano": piano["hash"],
 "nota": "modello dichiarato calibrato VM 4 vCPU/7,8GiB; speedup da rimisurare su coda reale",
}
with open(os.path.join(HERE,"gate.json"),"w") as f: json.dump(gate,f,indent=2,ensure_ascii=False)
with open(os.path.join(HERE,"piano.json"),"w") as f: json.dump(piano,f,indent=2,ensure_ascii=False)

img = Image.new("RGB",(1080,640),(16,14,38)); d = ImageDraw.Draw(img)
d.text((40,30),"Supporto20-7 AION - finire prima e meglio",fill=(255,210,60))
d.text((40,70),f"Livello animazione {piano['livello']}/100 -> FILM-3D 100 (assurdo 120)",fill=(240,240,255))
# barra livello
d.rectangle([40,110,1040,150],outline=(255,255,255))
d.rectangle([40,110,40+int(1000*piano['livello']/120),150],fill=(255,170,0))
d.text((40,165),"PRIMA: tutto insieme, duplicati, thrash/OOM",fill=(255,120,120))
d.rectangle([40,200,1040,245],fill=(200,60,60))
d.text((50,212),f"naive modello {minuti_naive} min - RAM richiesta {ram_naive} MB",fill=(255,255,255))
d.text((40,275),"DOPO: onde anti-contesa, help-pack asse debole, dedup, regole dure",fill=(120,255,160))
w = max(60,int(1000*piano['minuti_piano']/minuti_naive))
d.rectangle([40,310,40+w,355],fill=(40,200,120))
d.text((50+w,322),f"piano {piano['minuti_piano']} min modello - RAM max onda {piano['ram_max_onda']} MB",fill=(240,240,255))
righe=[f"pianificate {piano['pianificate']} in {len(piano['onde'])} onde, max 1 pesante/onda",
 f"duplicati cache {len(piano['duplicati_cache'])}, vietate bloccate {len(piano['bloccate_regole'])}, escalation {len(piano['escalation_mirko'])}",
 f"brief -{gate['brief_riduzione_pct']}%, merge {piano['gruppi_merge']} gruppi, speedup modello {speedup}x",
 "Gate PASS" if gate["pass"] else "Gate FAIL"]
for i,r in enumerate(righe): d.text((40,400+i*45),r,fill=(240,240,255))
img.save(os.path.join(HERE,"prima-dopo.png"))
print(json.dumps(gate,indent=2,ensure_ascii=False))
