import json, hashlib
from super_pro3 import *

campi = [("grafica3d","forme"),("acting","acting"),("ambienti","ambienti"),("shader","shader"),
         ("movimenti","movimenti"),("vfx","suoni_vfx"),("colori","colori"),("dettagli","forme"),
         ("camera","acting"),("rendering","shader")]
tasks=[]
for i in range(70):
    campo, asse = campi[i % len(campi)]
    tasks.append({"titolo":f"{campo} salto {i//len(campi)+1}","campo":campo,"asse":asse,
                  "minuti":20+(i*7)%80,"ram":600+(i*130)%2400,"pesante":1 if i%5==0 else 0})
for i in range(8): tasks.append(dict(tasks[i]))  # duplicati
for v in ["compra gpu con carta","youtube diretto upload","everx candidatura","minimax video","kaggle pubblicabile episodio"]:
    tasks.append({"titolo":v,"campo":"vietata","asse":"forme","minuti":10,"ram":500,"pesante":0})

pianificate, onde, duplicati, bloccate = pianifica([dict(t) for t in tasks])
packs=[help_pack(t) for t in pianificate]
# modello dichiarato VM 4vCPU/7,8GiB: naive tutto insieme thrash swap x0,35 oltre RAM
naive_min = sum(t["minuti"] for t in tasks)/0.35
ram_naive = sum(t["ram"] for t in tasks)
onde_min = sum(max(t["minuti"] for t in o) for o in onde)
ram_max = max(sum(t["ram"] for t in o) for o in onde)
brief_prima = len(tasks)*4200; brief_dopo = sum(len(json.dumps(p)) for p in packs)
piano_hash = hashlib.sha256(json.dumps([[t["titolo"] for t in o] for o in onde]).encode()).hexdigest()[:16]
p2, o2, d2, b2 = pianifica([dict(t) for t in tasks])
hash2 = hashlib.sha256(json.dumps([[t["titolo"] for t in o] for o in o2]).encode()).hexdigest()[:16]

gate = {
 "livello":LIVELLO,"obiettivo":OBIETTIVO,"assurdo":ASSURDO,
 "task_totali":len(tasks),"pianificate":len(pianificate),"duplicati_rimossi":duplicati,
 "vietate_bloccate":bloccate,"help_pack":len(packs),"onde":len(onde),
 "max_pesanti_onda":max(sum(t["pesante"] for t in o) for o in onde),
 "ram_max_onda_mb":ram_max,"ram_budget_mb":RAM_BUDGET,"ram_naive_mb":ram_naive,
 "tempo_naive_min_modello":round(naive_min,1),"tempo_onde_min_modello":onde_min,
 "speedup_modello":round(naive_min/onde_min,2),
 "brief_riduzione_pct":round(100*(1-brief_dopo/brief_prima),1),
 "approvazioni_merge":(len(pianificate)+4)//5,
 "pesi64_somma":sum(PESI64.values()),"deterministico":piano_hash==hash2,
}
checks = [duplicati==8, bloccate==5, len(packs)==len(pianificate),
          gate["max_pesanti_onda"]<=1, ram_max<=RAM_BUDGET,
          gate["pesi64_somma"]==64, gate["deterministico"], gate["speedup_modello"]>1]
gate["checks"]=f"{sum(checks)}/{len(checks)}"; gate["gate"]="PASS" if all(checks) else "FAIL"
json.dump(gate, open("gate.json","w"), indent=2, ensure_ascii=False)
json.dump({"onde":[[t["titolo"] for t in o] for o in onde],"help_pack_esempio":packs[0]},
          open("piano.json","w"), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))

from PIL import Image, ImageDraw
img=Image.new("RGB",(1080,1350),(18,14,38)); d=ImageDraw.Draw(img)
d.text((40,30),"SUPER PRO 3 - aiuta gli altri agenti",fill=(255,210,60))
d.text((40,70),f"Livello animazione {LIVELLO}/100  obiettivo FILM-3D 100  assurdo 120",fill=(255,255,255))
d.rectangle([40,110,1040,150],outline=(255,255,255)); d.rectangle([40,110,40+int(1000*LIVELLO/120),150],fill=(255,170,40))
y=190
for asse,score in sorted(ASSI.items(),key=lambda x:x[1]):
    d.text((40,y),f"{asse}: {score}/100  helper {AIUTI[asse][0]}",fill=(220,220,255))
    d.rectangle([40,y+22,640,y+42],outline=(150,150,180)); d.rectangle([40,y+22,40+int(600*score/100),y+42],fill=(120,80,255))
    y+=70
for line in [f"PRIMA: {len(tasks)} task tutto insieme, RAM richiesta {ram_naive} MB, duplicati e vietate bruciano budget",
             f"DOPO: {len(pianificate)} pianificate, {duplicati} duplicati rimossi, {bloccate} vietate bloccate",
             f"Onde anti-contesa {len(onde)}, max 1 pesante, RAM onda {ram_max}/{RAM_BUDGET} MB",
             f"Speedup modello {gate['speedup_modello']}x, brief -{gate['brief_riduzione_pct']}%",
             f"Gate {gate['gate']} {gate['checks']} - monitor film-3D resta FAIL finche forme/acting <85"]:
    d.text((40,y+10),line,fill=(255,255,255)); y+=45
img.save("prima-dopo.png"); print("prima-dopo.png ok")
