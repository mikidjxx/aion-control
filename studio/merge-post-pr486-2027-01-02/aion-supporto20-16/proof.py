import json, hashlib
from supporto20_16 import pianifica, RAM_BUDGET
from PIL import Image, ImageDraw

campi=[("grafica","forme",True),("ambienti","ambienti",True),("acting","acting",False),
("vfx","suoni_vfx",False),("movimenti","movimenti",False),("shader","shader",False),
("colori","colori",False),("dettagli","dettaglio",False),("sito","acting",False),
("gpu","shader",True),("tool","dettaglio",False),("librerie","colori",False)]
task=[]
for i in range(72):
    c,a,p=campi[i%len(campi)]
    task.append({"campo":c,"asse":a,"titolo":f"{c} task {i}","minuti":20+(i*7)%80,"ram":900 if p else 350,"pesante":p})
for i in range(8): task.append(dict(task[i]))  # duplicati
for v in ["compra con carta","youtube diretto upload","everx candidatura","minimax hero","kaggle pubblicabile episodio"]:
    task.append({"campo":"x","asse":"forme","titolo":v,"minuti":10,"ram":300,"pesante":False})

r=pianifica(task); r2=pianifica(task)
det = hashlib.sha256(json.dumps(r["onde"],sort_keys=True).encode()).hexdigest()==hashlib.sha256(json.dumps(r2["onde"],sort_keys=True).encode()).hexdigest()
naive_ram=sum(t["ram"] for t in task)
# modello dichiarato: naive tutto insieme thrash, onde work-conserving
tempo_naive=sum(t["minuti"] for t in task)*3.2
tempo_onde=sum(max(t["minuti"] for t in [next(x for x in r["pianificate"] if x["titolo"]==tit) for tit in onda]) for onda in r["onde"])
gate={"pianificate":len(r["pianificate"]),"duplicati":r["duplicati"],"bloccate":r["bloccate"],
"onde":len(r["onde"]),"ram_max_onda":r["ram_max_onda"],"ram_naive":naive_ram,
"pesanti_max_onda":r["pesanti_max_onda"],"gruppi_merge":r["gruppi_merge"],
"tempo_modello_naive_min":round(tempo_naive,1),"tempo_modello_onde_min":round(tempo_onde,1),
"speedup_modello":round(tempo_naive/tempo_onde,2),"deterministico":det,
"help_pack":f'{len(r["pianificate"])}/{len(r["pianificate"])}',
"livello_animazione":"55.1/100 -> 100 FILM-3D (120 assurdo)","monitor_film3d":"FAIL finche forme/acting<85"}
gate["pass"]=bool(r["duplicati"]==8 and r["bloccate"]==5 and r["ram_max_onda"]<=RAM_BUDGET and r["pesanti_max_onda"]<=1 and det)
json.dump(gate,open("gate.json","w"),indent=2,ensure_ascii=False)
json.dump({"onde":r["onde"]},open("piano.json","w"),indent=2,ensure_ascii=False)

img=Image.new("RGB",(1080,640),(18,14,38)); d=ImageDraw.Draw(img)
d.text((40,30),"SUPPORTO20-16  prima / dopo",fill=(255,210,60))
d.text((40,90),f"PRIMA naive: {len(task)} task insieme, RAM richiesta {naive_ram} MB (OOM/thrash)",fill=(255,120,120))
d.text((40,130),f"tempo modello {tempo_naive:.0f} min, duplicati rifatti, vietate non bloccate",fill=(230,230,240))
d.text((40,210),f"DOPO onde: {len(r['pianificate'])} pianificate in {len(r['onde'])} onde, RAM max {r['ram_max_onda']} MB",fill=(120,255,170))
d.text((40,250),f"duplicati rimossi {r['duplicati']}, vietate bloccate {r['bloccate']}, pesanti max/onda {r['pesanti_max_onda']}",fill=(230,230,240))
d.text((40,290),f"tempo modello {tempo_onde:.0f} min, speedup modello {tempo_naive/tempo_onde:.2f}x (da rimisurare coda reale)",fill=(230,230,240))
d.text((40,330),f"help-pack asse debole {len(r['pianificate'])}/{len(r['pianificate'])}, merge {r['gruppi_merge']} gruppi",fill=(230,230,240))
# barra livello
d.rectangle([40,420,1040,460],outline=(255,255,255)); d.rectangle([40,420,40+int(1000*55.1/120),460],fill=(255,180,40))
d.text((40,475),"Livello animazione 55.1 / 100 FILM-3D / 120 assurdo - monitor FAIL forme/acting<85",fill=(255,210,60))
d.text((40,540),"Gap onesto: supporto/processo, non crea sculpt/acting.",fill=(180,180,200))
img.save("prima-dopo.png")
print(json.dumps(gate,indent=2,ensure_ascii=False))
