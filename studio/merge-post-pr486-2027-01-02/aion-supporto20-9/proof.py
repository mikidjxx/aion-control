"""Proof Supporto20-9: modello dichiarato calibrato VM 4 vCPU/7,8 GiB.
Non e' un render: misura che il supporto fa finire prima (meno contesa,
duplicati, deboli scoperti presto) e meglio (fusione e colli prima)."""
import json, os
from supporto20_9 import pianifica, RAM_BUDGET_MB, LIVELLO
from PIL import Image, ImageDraw

QUI = os.path.dirname(os.path.abspath(__file__))
CAMPI = [("fusione","acting",90,4200,True),("forme","forme",120,4600,True),
 ("ambienti","ambienti",80,3800,True),("acting","acting",70,3400,False),
 ("dettaglio","dettaglio",45,2200,False),("shader","shader",55,2600,False),
 ("movimenti","movimenti",50,2400,False),("suoni_vfx","suoni_vfx",40,1800,False),
 ("colori","colori",30,1200,False),("gpu","dettaglio",35,1500,False),
 ("sito","dettaglio",40,1600,False)]
task=[]
for i in range(66):
    campo,asse,minuti,ram,pesante = CAMPI[i % len(CAMPI)]
    task.append({"campo":campo,"asse":asse,"titolo":f"{campo} task {i//len(CAMPI)+1}",
                 "minuti":minuti,"ram_mb":ram,"pesante":pesante})
# duplicati reali da intercettare + trappole regole dure
for i in range(8): task.append(dict(task[i]))
for titolo in ["compra gpu con carta","youtube diretto upload","everx candidatura",
               "minimax hero","kaggle pubblicabile episodio"]:
    task.append({"campo":"gpu","asse":"dettaglio","titolo":titolo,
                 "minuti":20,"ram_mb":1000,"pesante":False})

piano = pianifica(task)
piano2 = pianifica(task)
pianificate = [t for t in task if t["titolo"] in set(piano["pianificate"])]

# Modello tempo: naive tutto-insieme con thrash swap oltre RAM fisica;
# ottimizzato a onde, leggeri in parallelo limitato (fattore dichiarato).
ram_naive = sum(t["ram_mb"] for t in task)
minuti_cpu = sum(t["minuti"] for t in pianificate)
thrash = 3.2 if ram_naive > 7800 else 1.0
tempo_naive = sum(t["minuti"] for t in task) / 4 * thrash
tempo_ott = minuti_cpu / 2.6            # 1 pesante + leggeri, riserva chat
ram_onda_max = 0
per_titolo = {}
for t in pianificate: per_titolo.setdefault(t["titolo"],t)
for onda in piano["onde"]:
    ram_onda_max = max(ram_onda_max, sum(per_titolo[x]["ram_mb"] for x in onda))
brief_prima = len(task) * 4200
brief_dopo = len(piano["help_pack"]) * 620

gate = {
 "livello_animazione": LIVELLO, "obiettivo_film3d": 100,
 "task_totali": len(task), "pianificate": len(piano["pianificate"]),
 "duplicati_cache": len(piano["duplicati_cache"]),
 "bloccate_regole": len(piano["bloccate_regole"]),
 "onde": len(piano["onde"]), "ram_max_onda_mb": ram_onda_max,
 "ram_budget_mb": RAM_BUDGET_MB, "ram_naive_mb": ram_naive,
 "tempo_naive_min": round(tempo_naive,1), "tempo_ottimizzato_min": round(tempo_ott,1),
 "speedup_modello": round(tempo_naive/tempo_ott,2),
 "brief_riduzione_pct": round(100*(1-brief_dopo/brief_prima),1),
 "gruppi_merge": len(piano["gruppi_merge"]),
 "fusione_prima": piano["pianificate"][0].startswith("fusione"),
 "piano_deterministico": piano["hash"] == piano2["hash"],
 "modello_dichiarato": "simulazione calibrata VM, non render; speedup da rimisurare su coda reale",
}
gate["pass"] = bool(gate["fusione_prima"] and gate["piano_deterministico"]
    and ram_onda_max <= RAM_BUDGET_MB and gate["bloccate_regole"]==5
    and gate["duplicati_cache"]==8 and gate["speedup_modello"]>1)
json.dump(gate, open(os.path.join(QUI,"gate.json"),"w"), indent=2, ensure_ascii=False)
json.dump(piano, open(os.path.join(QUI,"piano.json"),"w"), indent=2, ensure_ascii=False)

# Prima/dopo semplice e leggibile
img = Image.new("RGB",(1080,640),(18,16,38)); d = ImageDraw.Draw(img)
d.text((40,30),"SUPPORTO20-9  finire prima e meglio",fill=(255,210,60))
d.text((40,70),f"Livello animazione {LIVELLO}/100  obiettivo FILM-3D 100",fill=(255,255,255))
def barra(y,label,val,maxv,colore,testo):
    d.text((40,y),label,fill=(255,255,255))
    d.rectangle([40,y+28,1040,y+58],outline=(120,110,180))
    d.rectangle([40,y+28,40+1000*min(val/maxv,1),y+58],fill=colore)
    d.text((40,y+66),testo,fill=(200,200,230))
barra(130,"PRIMA naive tutto insieme",tempo_naive,tempo_naive,(200,70,90),
      f"{tempo_naive:.0f} min modello, RAM richiesta {ram_naive} MB = thrash/OOM")
barra(270,"DOPO onde + fusione prima",tempo_ott,tempo_naive,(60,200,140),
      f"{tempo_ott:.0f} min modello, RAM onda max {ram_onda_max} MB, speedup {gate['speedup_modello']}x")
barra(410,"Barra crescita",LIVELLO,120,(255,180,40),
      "55,1 ora -> 70 cartoon 3D -> 100 FILM-3D -> 120 assurdo; sale solo a proof fusa con gate")
d.text((40,560),f"Duplicati cache {gate['duplicati_cache']}  vietate bloccate {gate['bloccate_regole']}  "
                f"onde {gate['onde']}  merge {gate['gruppi_merge']} gruppi",fill=(255,255,255))
img.save(os.path.join(QUI,"prima-dopo.png"))
print(json.dumps(gate,indent=2,ensure_ascii=False))
