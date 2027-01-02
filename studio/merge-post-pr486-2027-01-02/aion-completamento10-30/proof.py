import json, hashlib
from PIL import Image, ImageDraw
from completamento10_30 import pianifica, ASSI

p = pianifica()
p2 = pianifica()
deterministico = json.dumps(p, sort_keys=True) == json.dumps(p2, sort_keys=True)

gate = {
 "agente": "Completamento10-30",
 "livello_iniziale": p["livello_iniziale"],
 "target": p["target"],
 "livello_proiettato": p["livello_proiettato"],
 "target_raggiunto_proiezione": p["raggiunto"],
 "assi_iniziali": p["assi_iniziali"],
 "assi_proiettati": p["assi_proiettati"],
 "interventi_scelti": p["scelti"],
 "onde": p["onde"],
 "minuti_totali": p["minuti_totali"],
 "ram_max_onda_mb": p["ram_max_onda"],
 "pesanti_max_onda": p["pesanti_max_onda"],
 "deterministico": deterministico,
 "gate": "PASS" if (p["raggiunto"] and deterministico and p["ram_max_onda"]<=5200 and p["pesanti_max_onda"]<=1) else "FAIL",
 "monitor_film3d": "FAIL",
 "zero_spend": True, "niente_carta": True, "merge": False,
 "nota": "Proiezione modello: livello reale 55.1/100 finche' proof fusa non passa gate Monitor; 64 e' traguardo intermedio verso 70 cartoon 3D credibile, 100 film-3D, 120 assurdo.",
}
open("gate.json","w").write(json.dumps(gate, indent=2, ensure_ascii=False))
open("piano.json","w").write(json.dumps(p, indent=2, ensure_ascii=False))

# prima/dopo barre assi
W,H=900,560
img=Image.new("RGB",(W,H),(18,16,38)); d=ImageDraw.Draw(img)
d.text((30,20),"AION Completamento10-30  livello 55.1 -> proiettato %.1f (target 64)"%p["livello_proiettato"],fill=(255,220,120))
y=70
for a in ASSI:
    d.text((30,y),a,fill=(230,230,255))
    d.rectangle([170,y,170+ASSI[a]*6,y+16],fill=(110,110,160))
    d.rectangle([170,y+20,170+p["assi_proiettati"][a]*6,y+36],fill=(255,180,40))
    d.text((180+ASSI[a]*6,y),str(ASSI[a]),fill=(200,200,220))
    d.text((180+p["assi_proiettati"][a]*6,y+20),str(p["assi_proiettati"][a]),fill=(255,220,120))
    y+=64
d.line([170+64*6,60,170+64*6,H-30],fill=(80,255,180),width=3)
d.text((170+64*6-20,H-25),"64",fill=(80,255,180))
img.save("prima-dopo.png")
print(json.dumps(gate, indent=2, ensure_ascii=False))
