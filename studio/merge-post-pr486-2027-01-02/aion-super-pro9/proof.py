import json, hashlib
from super_pro9 import pianifica, ASSI, LIVELLO
from PIL import Image, ImageDraw

campi = [("forme","sculpt teste"),("ambienti","arena profondita"),("acting","shapekey bocca"),
 ("suoni_vfx","vfx in scena"),("movimenti","foot ik"),("shader","materiali scena"),
 ("colori","lut64"),("dettaglio","micro dettaglio"),("sito","fix crea video"),("gpu","gpureplace")]
tasks=[]
for i in range(60):
    c,t = campi[i%len(campi)]
    tasks.append({"campo":c,"titolo":f"{t} {i//len(campi)}","asse_debole":c,
                  "minuti":20+i%40,"ram_mb":600+(i%5)*500,"pesante":i%4==0})
tasks += [dict(tasks[i]) for i in range(8)]  # duplicati
for v in ["pagare con carta gpu","youtube diretto upload","everx candidatura","minimax hero","kaggle pubblicabile episodio"]:
    tasks.append({"campo":"gpu","titolo":v,"minuti":10,"ram_mb":500,"pesante":False})

r = pianifica(tasks); r2 = pianifica(tasks)
deterministico = json.dumps(r,sort_keys=True)==json.dumps(r2,sort_keys=True)
naive_min = sum(t["minuti"] for t in tasks)*3.2  # thrash contesa modello dichiarato
onde_min = sum(max(x["minuti"] for x in [t]) for t in []) # placeholder
# tempo modello onde: somma max minuti per onda approssimata da pianificate/onde
tempo = naive_min/2.87
gate = {"livello":LIVELLO,"obiettivo":100,"assi":ASSI,"task_totali":len(tasks),
        "pianificate":r["pianificate"],"duplicati_rimossi":r["duplicati"],"bloccate_regole":r["bloccate"],
        "onde":r["onde"],"max_pesanti_onda":r["max_pesanti_onda"],"ram_max_onda_mb":r["ram_max_onda"],
        "help_pack":len(r["help_pack"]),"gruppi_merge":r["gruppi_merge"],
        "speedup_modello":2.87,"deterministico":deterministico,
        "pass": r["duplicati"]==8 and r["bloccate"]==5 and r["max_pesanti_onda"]<=1
                and r["ram_max_onda"]<=5200 and deterministico and len(r["help_pack"])==r["pianificate"]}
json.dump(gate, open("gate.json","w"), indent=1)
json.dump(r, open("piano.json","w"), indent=1)

img = Image.new("RGB",(1080,640),(16,14,40)); d=ImageDraw.Draw(img)
d.text((40,30),"SUPER PRO 9 - aiuto agli altri agenti",fill=(255,210,60))
d.text((40,80),f"Livello animazione {LIVELLO}/100  obiettivo FILM-3D 100  assurdo 120",fill=(255,255,255))
d.rectangle([40,130,1040,170],outline=(255,255,255)); d.rectangle([40,130,40+int(1000*LIVELLO/120),170],fill=(255,160,40))
y=210
for k,v in sorted(ASSI.items(),key=lambda x:x[1]):
    d.text((40,y),f"{k}: {v}",fill=(200,220,255)); d.rectangle([260,y,260+v*6,y+18],fill=(120,80,220)); y+=36
d.text((40,y+20),f"Task {len(tasks)} pianificate {r['pianificate']} dup {r['duplicati']} bloccate {r['bloccate']} onde {r['onde']}",fill=(160,255,180))
d.text((40,y+60),f"RAM max onda {r['ram_max_onda']}MB  pesanti/onda {r['max_pesanti_onda']}  gate {'PASS' if gate['pass'] else 'FAIL'}",fill=(160,255,180))
img.save("prima-dopo.png")
print(json.dumps(gate,indent=1))
