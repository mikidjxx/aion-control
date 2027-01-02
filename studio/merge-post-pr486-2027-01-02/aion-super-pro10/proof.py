"""Proof SuperPro10: backlog realistico campi AION, modello dichiarato VM 4vCPU/7,8GiB."""
import json, hashlib
from super_pro10 import pianifica, LIVELLO, OBIETTIVO, ASSI
from PIL import Image, ImageDraw

campi=[("forme",True,2400,90),("acting",True,2000,80),("ambienti",True,1800,70),
 ("dettaglio",False,700,40),("shader",False,800,45),("movimenti",False,600,35),
 ("suoni",False,400,25),("colori",False,500,30),("vfx",False,900,50),
 ("gpu",False,600,40),("sito",False,500,35),("tool",False,600,40),
 ("librerie",False,700,45),("camera",False,600,35)]
task=[]
for i in range(5):
    for c,p,r,m in campi:
        task.append({"titolo":f"{c} salto qualita giro{i+1}","campo":c,"pesante":p,"ram":r,"minuti":m,"valore":2 if c in("forme","acting","ambienti") else 1})
# duplicati + trappole regole dure
task += [dict(task[0]),dict(task[1]),dict(task[3]),dict(task[10]),
 {"titolo":"gpu con carta","campo":"gpu","pesante":False,"ram":500,"minuti":20},
 {"titolo":"youtube diretto upload","campo":"sito","pesante":False,"ram":500,"minuti":20},
 {"titolo":"everx candidatura","campo":"gpu","pesante":False,"ram":500,"minuti":20},
 {"titolo":"minimax hero","campo":"gpu","pesante":False,"ram":500,"minuti":20},
 {"titolo":"kaggle pubblicabile episodio","campo":"gpu","pesante":False,"ram":500,"minuti":20}]
p=pianifica(task); p2=pianifica(task)
# modello: naive tutto insieme thrash swap x0,35 oltre RAM fisica; ottimizzato onde work-conserving
minuti=sum(t["minuti"] for t in task)
ram_naive=sum(t["ram"] for t in task)
naive=minuti/0.35
ott=sum(max(t["minuti"] for t in o) for o in p["onde"])  # onda = parallelo limitato, pesante seriale
brief_prima=len(task)*4200; brief_dopo=sum(len(json.dumps(h)) for h in p["help_pack"])
gate={
 "livello_animazione":LIVELLO,"obiettivo_film3d":OBIETTIVO,"assi":ASSI,
 "task_totali":len(task),"pianificate":len(p["pianificate"]),
 "duplicati_diventati_helper":len(p["duplicati_helper"]),"bloccate_regole":len(p["bloccate"]),
 "help_pack":len(p["help_pack"]),"onde":len(p["onde"]),
 "ram_max_onda_mb":p["ram_max_onda"],"max_pesanti_onda":p["max_pesanti_onda"],
 "ram_naive_mb":ram_naive,"tempo_naive_min_modello":round(naive,1),
 "tempo_ottimizzato_min_modello":ott,"speedup_modello":round(naive/ott,2),
 "brief_caratteri_prima":brief_prima,"brief_caratteri_dopo":brief_dopo,
 "brief_riduzione_pct":round(100*(1-brief_dopo/brief_prima),1),
 "gruppi_merge_approvazioni":p["gruppi_merge"],
 "deterministico": hashlib.sha256(json.dumps([[t["titolo"] for t in o] for o in p["onde"]]).encode()).hexdigest()
                  == hashlib.sha256(json.dumps([[t["titolo"] for t in o] for o in p2["onde"]]).encode()).hexdigest(),
 "monitor_film3d":"FAIL finche forme/acting <85",
 "modello_dichiarato":"simulazione calibrata VM, non misura agenti veri; speedup gonfiato da thrash naive",
}
gate["PASS"]=bool(gate["deterministico"] and gate["max_pesanti_onda"]<=1 and gate["ram_max_onda_mb"]<=5200
  and gate["bloccate_regole"]==5 and gate["help_pack"]==gate["pianificate"] and gate["speedup_modello"]>1)
json.dump(gate,open("gate.json","w"),ensure_ascii=False,indent=1)
json.dump({"onde":[[t["titolo"] for t in o] for o in p["onde"]],"help_pack":p["help_pack"][:5]},
          open("piano.json","w"),ensure_ascii=False,indent=1)
# prima/dopo
img=Image.new("RGB",(1080,640),(18,14,38)); d=ImageDraw.Draw(img)
d.text((40,30),"SUPER PRO 10 - aiuta gli altri agenti",fill=(255,210,60))
d.text((40,70),f"Livello animazione {LIVELLO}/100  obiettivo FILM-3D {OBIETTIVO}  assurdo 120",fill=(255,255,255))
d.rectangle([40,110,1040,150],outline=(255,255,255)); d.rectangle([40,110,40+int(1000*LIVELLO/120),150],fill=(255,170,30))
for x,lab in [(50,"50"),(70,"70 cartoon3D"),(85,"85"),(100,"100 FILM-3D"),(120,"120")]:
    px=40+int(1000*x/120); d.line([px,105,px,155],fill=(120,220,255)); d.text((px-20,160),lab,fill=(180,230,255))
righe=[f"PRIMA: {len(task)} task insieme, RAM richiesta {ram_naive} MB, duplicati rifatti, FAIL a render finito",
 f"DOPO: {gate['pianificate']} pianificate, {gate['duplicati_diventati_helper']} duplicati->helper, {gate['bloccate_regole']} vietate bloccate",
 f"Onde anti-contesa {gate['onde']}, max pesanti/onda {gate['max_pesanti_onda']}, RAM max onda {gate['ram_max_onda_mb']} MB",
 f"Help-pack asse debole {gate['help_pack']}/{gate['pianificate']}, brief -{gate['brief_riduzione_pct']}%",
 f"Tempo modello {gate['tempo_naive_min_modello']} -> {ott} min (speedup {gate['speedup_modello']}x dichiarato)",
 f"Approvazioni Mirko: {len(task)} -> {gate['gruppi_merge_approvazioni']} gruppi merge",
 "Blocchi veri: forme 45, ambienti 48, acting 52  |  monitor film-3D FAIL onesto",
 f"GATE {'PASS' if gate['PASS'] else 'FAIL'}"]
for i,r in enumerate(righe): d.text((40,220+i*48),r,fill=(255,255,255) if i<7 else (120,255,150))
img.save("prima-dopo.png")
print(json.dumps(gate,ensure_ascii=False,indent=1))
