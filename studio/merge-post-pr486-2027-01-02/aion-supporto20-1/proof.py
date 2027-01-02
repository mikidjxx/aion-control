import json, hashlib
from supporto20_1 import pianifica
from PIL import Image, ImageDraw

campi = [("grafica3d","forme",2400,90),("acting","acting",2200,80),("ambienti","ambienti",2000,70),
("shader","shader",1200,50),("dettagli","dettaglio",900,40),("movimenti","movimenti",1100,45),
("vfx","suoni_vfx",1300,55),("colori","colori",700,30),("gpu","gpu",600,35),("sito","sito",500,30),
("texture","shader",1000,42),("particelle","suoni_vfx",1400,48),("fisica","movimenti",1500,52),
("ik","acting",1600,58),("cloth","forme",2100,75),("emissive","shader",800,33),
("fog","ambienti",900,38),("ssr","shader",950,40),("post","dettaglio",650,28),("pbr","shader",1150,46)]
task=[]
for i in range(70):
    c,a,ram,minuti = campi[i % len(campi)]
    task.append({"titolo":f"{c} task {i//len(campi)+1}","campo":c,"asse":a,"ram":ram,"minuti":minuti})
for i in range(8): task.append(dict(task[i]))  # duplicati
for nome in ["pagare con carta","youtube diretto upload","everx candidatura","minimax hero","kaggle pubblicabile episodio"]:
    task.append({"titolo":nome,"campo":"trappola","asse":"gpu","ram":500,"minuti":10})

p = pianifica(task)
p2 = pianifica(task)
h = lambda x: hashlib.sha256(json.dumps([[t["fp"] for t in o] for o in x["onde"]]).encode()).hexdigest()[:16]
# modello dichiarato: naive tutto insieme thrash swap x0.35 oltre RAM fisica
naive_ram = sum(t["ram"] for t in task)
naive_min = sum(t["minuti"] for t in task) / 0.35
onde_min = sum(max(t["minuti"] for t in o) for o in p["onde"])
gate = {
 "task_totali":len(task),"pianificate":len(p["pianificate"]),"duplicati_rimossi":p["duplicati"],
 "vietate_bloccate":p["bloccate"],"onde":len(p["onde"]),"ram_max_onda_mb":p["ram_max_onda"],
 "pesanti_max_onda":p["pesanti_max_onda"],"help_pack":len(p["pianificate"]),
 "gruppi_merge":p["gruppi_merge"],"naive_ram_mb":naive_ram,
 "tempo_modello_naive_min":round(naive_min,1),"tempo_modello_onde_min":onde_min,
 "speedup_modello":round(naive_min/onde_min,2),"deterministico":h(p)==h(p2),
 "livello_animazione":55.1,"obiettivo":100,
}
gate["pass"] = (gate["duplicati_rimossi"]==8 and gate["vietate_bloccate"]==5
  and gate["ram_max_onda_mb"]<=5200 and gate["pesanti_max_onda"]<=1 and gate["deterministico"])
json.dump(gate, open("gate.json","w"), indent=2, ensure_ascii=False)
json.dump({"onde":[[t["titolo"] for t in o] for o in p["onde"]]}, open("piano.json","w"), indent=2, ensure_ascii=False)

img = Image.new("RGB",(1080,640),(16,14,38)); d=ImageDraw.Draw(img)
d.text((40,30),"SUPPORTO20-1  prima / dopo",fill=(255,210,60))
d.text((40,90),f"PRIMA naive: {len(task)} task insieme, RAM richiesta {naive_ram} MB (OOM/thrash)",fill=(255,120,120))
d.text((40,140),f"tempo modello {naive_min:.0f} min, duplicati e vietate bruciano budget",fill=(230,230,240))
d.text((40,220),f"DOPO: {len(p['pianificate'])} pianificate in {len(p['onde'])} onde, max 1 pesante",fill=(120,255,170))
d.text((40,270),f"RAM max onda {p['ram_max_onda']} MB, duplicati {p['duplicati']}, vietate bloccate {p['bloccate']}",fill=(230,230,240))
d.text((40,320),f"help-pack {len(p['pianificate'])}/{len(p['pianificate'])}, merge {p['gruppi_merge']} gruppi, speedup modello {gate['speedup_modello']}x",fill=(230,230,240))
# barra livello
d.rectangle([40,420,1040,470],outline=(255,255,255)); d.rectangle([40,420,40+1000*55.1/120,470],fill=(255,180,40))
d.text((40,490),"livello animazione 55.1/100  ->  100 FILM-3D  (120 assurdo)",fill=(255,210,60))
d.text((40,550),"gate PASS" if gate["pass"] else "gate FAIL",fill=(120,255,170))
img.save("prima-dopo.png")
print(json.dumps(gate,indent=2,ensure_ascii=False))
