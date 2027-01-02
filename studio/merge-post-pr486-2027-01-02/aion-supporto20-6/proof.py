import json, os
from PIL import Image, ImageDraw
from supporto20_6 import pianifica, PESI64

BASE=os.path.dirname(os.path.abspath(__file__))
campi=[("grafica","forme",1),("acting","acting",1),("ambienti","ambienti",0),
("dettagli","dettaglio",0),("shader","shader",0),("fisica","movimenti",0),
("vfx","suoni",0),("colori","colori",0),("sito","dettaglio",0),("gpu","movimenti",1),
("texture","shader",0),("particelle","suoni",0),("cloth","movimenti",1),("ik","acting",0)]
task=[]
for i in range(70):
    campo,asse,pesante=campi[i%len(campi)]
    task.append({"titolo":f"{campo} task {i//len(campi)+1}","campo":campo,"asse":asse,
                 "minuti":20+(i*7)%70,"ram":1800 if pesante else 500+(i*137)%900,
                 "pesante":bool(pesante),"impatto":1.0+(i%5)*0.2})
task += [dict(task[0]),dict(task[1]),dict(task[2]),dict(task[3]),dict(task[4]),dict(task[5]),dict(task[6]),dict(task[7])]
for nome in ["pagare con carta","youtube diretto upload","everx candidatura","minimax video","kaggle pubblicabile episodio"]:
    task.append({"titolo":nome,"campo":"vietata","asse":"forme","minuti":30,"ram":500})
p=pianifica(task); p2=pianifica(task)
gate={"task_totali":len(task),"pianificate":p["pianificate"],"duplicati_rimossi":len(p["duplicati"]),
"bloccate_regole":len(p["bloccate"]),"onde":len(p["onde"]),"ram_max_onda_mb":p["ram_max_onda"],
"ram_naive_mb":p["ram_naive"],"tempo_modello_min":p["tempo_modello_min"],
"tempo_naive_min":p["tempo_naive_min"],"speedup_modello":p["speedup_modello"],
"help_pack":p["help_pack"],"merge_gruppi":p["merge_gruppi"],"pesi64_somma":sum(PESI64.values()),
"deterministico":p["piano_hash"]==p2["piano_hash"],"piano_hash":p["piano_hash"],
"livello_animazione":"55.1/100","obiettivo":"100 FILM-3D, 120 assurdo automatizzato"}
gate["pass"]=bool(gate["pianificate"]==70 and gate["duplicati_rimossi"]==8 and gate["bloccate_regole"]==5
 and gate["ram_max_onda_mb"]<=5200 and gate["help_pack"]==70 and gate["pesi64_somma"]==64
 and gate["deterministico"] and gate["speedup_modello"]>1)
json.dump(gate,open(os.path.join(BASE,"gate.json"),"w"),indent=2,ensure_ascii=False)
json.dump(p,open(os.path.join(BASE,"piano.json"),"w"),indent=2,ensure_ascii=False)
img=Image.new("RGB",(1080,620),(18,14,38)); d=ImageDraw.Draw(img)
d.text((40,30),"SUPPORTO20-6  prima -> dopo",fill=(255,210,60))
d.text((40,90),f"PRIMA naive: RAM {gate['ram_naive_mb']} MB  tempo modello {gate['tempo_naive_min']} min",fill=(255,120,120))
d.rectangle([40,140,40+min(950,gate['ram_naive_mb']//80),190],fill=(200,60,60))
d.text((40,230),f"DOPO onde: RAM max {gate['ram_max_onda_mb']} MB  tempo {gate['tempo_modello_min']} min  speedup {gate['speedup_modello']}x",fill=(120,255,170))
d.rectangle([40,280,40+min(950,gate['ram_max_onda_mb']//8),330],fill=(60,200,120))
d.text((40,380),f"task {gate['pianificate']}  duplicati {gate['duplicati_rimossi']}  bloccate {gate['bloccate_regole']}  onde {gate['onde']}",fill=(240,240,255))
d.text((40,430),f"help-pack {gate['help_pack']}/{gate['pianificate']}  merge gruppi {gate['merge_gruppi']}  gate {'PASS' if gate['pass'] else 'FAIL'}",fill=(240,240,255))
d.text((40,500),"Livello animazione 55.1/100 -> obiettivo 100 FILM-3D (120 assurdo)",fill=(255,210,60))
d.text((40,545),"Modello dichiarato: supporto/pipeline, non sculpt/acting.",fill=(180,180,210))
img.save(os.path.join(BASE,"prima-dopo.png"))
print(json.dumps(gate,indent=2,ensure_ascii=False))
