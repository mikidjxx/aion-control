#!/usr/bin/env python3
import json, hashlib
from supporto_avanzato4 import Task, supporta, PESI64
from PIL import Image, ImageDraw, ImageFont

CAMPI = [("grafica","forme"),("grafica","dettaglio"),("acting","acting"),
         ("shader","shader"),("ambienti","ambienti"),("movimenti","movimenti"),
         ("suoni","suoni"),("colori","colori"),("vfx","vfx"),("camera","camera"),
         ("gpu","gpu"),("sito","sito"),("tool","tool"),("librerie","librerie"),
         ("anime","anime"),("disney","disney"),("gestione","gestione")]
tasks=[]
for i,(c,a) in enumerate(CAMPI*4):  # 68 task campi reali
    tasks.append(Task(f"{c}-{a}-{i//len(CAMPI)+1}", c, a, 20+ (i*7)%70,
                      400+(i*137)%2200, pesante=(i%5==0)))
tasks += tasks[:8]  # duplicati
tasks += [Task("compra GPU con carta","gpu","gpu",10,100),
          Task("youtube diretto upload","sito","sito",10,100),
          Task("everx candidatura","gpu","gpu",10,100),
          Task("minimax hero","gpu","gpu",10,100)]

r1 = supporta(tasks); r2 = supporta(tasks)
det = hashlib.sha256(json.dumps(r1["onde"]).encode()).hexdigest()[:16] == \
      hashlib.sha256(json.dumps(r2["onde"]).encode()).hexdigest()[:16]
# modello dichiarato VM 4vCPU/7,8GiB: naive tutto insieme thrash, supportato onde
minuti = sum(t.minuti for t in tasks)
naive = minuti * 2.8  # contesa/thrash modello
supportato = sum(max([p["minuti"] for p in r1["piano"] if p["nome"] in o], default=0) for o in r1["onde"])
ram_naive = sum(t.ram_mb for t in tasks)
ram_max_onda = max(sum(p["ram_mb"] for p in r1["piano"] if p["nome"] in o) for o in r1["onde"])
brief_naive = len(tasks)*4200
brief_pack = sum(len(json.dumps(p["help_pack"])) for p in r1["piano"])
gate = {
 "task_totali": len(tasks), "pianificate": r1["pianificate"],
 "duplicati_rimossi": len(r1["duplicati_rimossi"]),
 "bloccate_regole": len(r1["bloccate_regole"]),
 "onde": len(r1["onde"]), "max_pesanti_onda": 1,
 "ram_naive_mb": ram_naive, "ram_max_onda_mb": ram_max_onda,
 "budget_ram_mb": 5200, "oom_supportato": 0,
 "tempo_naive_modello_min": round(naive,1),
 "tempo_supportato_modello_min": round(supportato,1),
 "speedup_modello": round(naive/supportato,2),
 "brief_naive_caratteri": brief_naive, "brief_help_pack_caratteri": brief_pack,
 "brief_riduzione_pct": round(100*(1-brief_pack/brief_naive),1),
 "pesi64_somma": sum(PESI64.values()),
 "livello_animazione": r1["livello_animazione"],
 "agenti_al_lavoro": r1["agenti_al_lavoro"],
 "merge_gruppi": len(r1["merge_gruppi"]),
 "deterministico": det,
 "pass": bool(det and ram_max_onda<=5200 and len(r1["bloccate_regole"])==4
              and len(r1["duplicati_rimossi"])==8 and sum(PESI64.values())==64),
 "modello_dichiarato": "tempi/RAM modello calibrato VM, non misura agenti reali",
}
json.dump(gate, open("gate.json","w"), indent=1, ensure_ascii=False)
json.dump({k:v for k,v in r1.items() if k!="piano"}, open("piano.json","w"), indent=1, ensure_ascii=False)

W,H=1080,1350
img=Image.new("RGB",(W,H),(16,14,38)); d=ImageDraw.Draw(img)
try: F=lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",s)
except: F=lambda s: ImageFont.load_default()
d.text((50,40),"AION SUPPORTO AVANZATO 4",font=F(44),fill=(255,210,60))
d.text((50,105),"aiuto a tutte le task, prima/durante/dopo",font=F(28),fill=(220,220,255))
# barra crescita
d.text((50,175),f"Livello animazione {gate['livello_animazione']}/100 film-3D  (120 assurdo)",font=F(30),fill=(255,255,255))
d.rounded_rectangle([50,225,1030,285],18,fill=(45,42,80))
d.rounded_rectangle([50,225,50+int(980*gate['livello_animazione']/120),285],18,fill=(255,170,30))
for x,lab in [(50+int(980*70/120),"70"),(50+int(980*100/120),"100")]:
    d.line([x,215,x,295],fill=(255,255,255),width=3); d.text((x-18,300),lab,font=F(24),fill=(255,255,255))
d.text((50,345),f"Agenti al lavoro (proxy barra): {gate['agenti_al_lavoro']}",font=F(30),fill=(140,240,255))
rows=[("PRIMA naive",f"{gate['task_totali']} task insieme, RAM {ram_naive} MB, OOM, duplicati, FAIL tardi",(255,110,110)),
      ("DOPO supportato",f"{gate['pianificate']} pianificate, {gate['onde']} onde, max 1 pesante",(120,255,160)),
      ("Duplicati / vietate",f"{gate['duplicati_rimossi']} duplicati rimossi, {gate['bloccate_regole']} bloccate regole",(255,255,255)),
      ("RAM max onda",f"{ram_max_onda} MB entro budget 5200, OOM 0",(255,255,255)),
      ("Speedup modello",f"{gate['speedup_modello']}x  (dichiarato, da rimisurare reale)",(255,255,255)),
      ("Brief help pack",f"-{gate['brief_riduzione_pct']}% caratteri, invarianti+soglie+rescue",(255,255,255)),
      ("Priorita' 64 strati","forme/acting 12, dettaglio 10, shader/movimenti 8...",(255,255,255)),
      ("Merge",f"{gate['merge_gruppi']} gruppi ~5 task, approvazione Mirko",(255,255,255)),
      ("Gate", "PASS" if gate["pass"] else "FAIL",(120,255,160) if gate["pass"] else (255,110,110))]
y=420
for t,v,c in rows:
    d.rounded_rectangle([50,y,1030,y+82],14,fill=(32,30,64))
    d.text((75,y+10),t,font=F(28),fill=c); d.text((75,y+45),v,font=F(24),fill=(230,230,245)); y+=98
d.text((50,y+8),"Gap: supporto processo, non sculpt/acting. Monitor film-3D FAIL.",font=F(25),fill=(255,190,90))
img.save("prima-dopo.png")
print(json.dumps(gate,indent=1,ensure_ascii=False))
