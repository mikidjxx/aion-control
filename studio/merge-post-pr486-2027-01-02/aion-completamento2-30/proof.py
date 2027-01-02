import json, hashlib
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from completamento2_30 import piano, punteggio, BASE, TARGET

QUI=Path(__file__).parent
p=piano(); p2=piano()
checks={
 "baseline_55_1_circa": abs(p["punteggio_baseline"]-55.1)<0.2,
 "proiezione_almeno_64": p["punteggio_proiettato"]>=64.0,
 "fusione_obbligatoria_inclusa": "fusione-proof" in p["task_scelte"],
 "ram_onda_le_5200": p["ram_max_onda_mb"]<=5200,
 "max_1_pesante_onda": p["pesanti_max_onda"]<=1,
 "deterministico": p==p2,
 "onesta_proiezione_non_misura": "NON misura" in p["natura"],
}
gate={"pass":all(checks.values()),"checks":checks,**p,
      "hash":hashlib.sha256(json.dumps(p,sort_keys=True).encode()).hexdigest()[:16]}
(QUI/"gate.json").write_text(json.dumps(gate,indent=2,ensure_ascii=False))
(QUI/"piano.json").write_text(json.dumps(p,indent=2,ensure_ascii=False))

# prima/dopo: assi baseline vs proiettati, target 64
W,H=1080,1350; img=Image.new("RGB",(W,H),(18,16,38)); d=ImageDraw.Draw(img)
try: F=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",40); f=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",30); fs=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",25)
except: F=f=fs=ImageFont.load_default()
d.text((50,40),"AION Completamento2-30",font=F,fill=(255,205,60))
d.text((50,100),f"Qualita' {p['punteggio_baseline']} -> {p['punteggio_proiettato']} (target >=64)",font=f,fill=(255,255,255))
d.text((50,145),"PROIEZIONE modello, non misura film-3D",font=fs,fill=(255,150,150))
y=220
for k in BASE:
    d.text((50,y),k,font=f,fill=(230,230,255)); y+=42
    for val,col in [(BASE[k],(120,120,160)),(p["assi_proiettati"][k],(255,190,40))]:
        d.rectangle([50,y,50+int(val*8.5),y+26],fill=col)
        d.text((60+int(val*8.5),y),f"{val:.0f}",font=fs,fill=(255,255,255)); y+=34
    y+=18
# linea target 64 sulla scala barre (x=50+64*8.5)
x=50+int(64*8.5); d.line([x,210,x,y],fill=(80,255,160),width=4)
d.text((x-30,y+10),"64",font=f,fill=(80,255,160))
d.text((50,y+60),f"Task scelte: {len(p['task_scelte'])}  Minuti modello: {p['minuti_totali']}  Onde: {len(p['onde'])}",font=fs,fill=(220,220,255))
img.save(QUI/"prima-dopo.png")
print(json.dumps(gate,indent=2,ensure_ascii=False))
assert gate["pass"]
