import os, json, sys
sys.path.insert(0, os.path.dirname(__file__))
from supervisore_super2 import audit, score_campi, piano
from PIL import Image, ImageDraw
base=os.path.expanduser("~/workspace/your_files")
load=os.getloadavg()[0]
righe=audit(base); campi=score_campi(righe); p=piano(righe, round(load,2))
print(json.dumps({"piano":p,"campi":campi},ensure_ascii=False,indent=1))
W,H=1080,1350
img=Image.new("RGB",(W,H),(18,14,38)); d=ImageDraw.Draw(img)
d.text((40,30),"SUPERVISORE SUPER 2 - AION",fill=(255,210,60))
d.text((40,70),f"cartelle audit {p['cartelle']}  complete {p['complete']}  incomplete {p['incomplete']}",fill=(255,255,255))
d.text((40,100),f"gruppi duplicati {p['gruppi_duplicati']}  load {p['load']}  max pesanti {p['max_pesanti']}",fill=(180,220,255))
y=160
for c,v in campi.items():
    d.text((40,y),f"{c}  n={v['n']} incomplete={v['incomplete']}",fill=(255,255,255))
    d.rectangle([40,y+28,1040,y+58],outline=(120,120,160))
    d.rectangle([40,y+28,40+int(1000*v['completezza_media']),y+58],fill=(255,170,40))
    d.text((50,y+34),f"completezza {v['completezza_media']*100:.0f}%",fill=(20,10,40))
    y+=110
d.text((40,y+10),"Livello animazione 55.1/100 -> obiettivo FILM-3D 100",fill=(255,210,60))
d.rectangle([40,y+45,1040,y+85],outline=(120,120,160))
d.rectangle([40,y+45,40+int(1000*0.551),y+85],fill=(80,220,160))
d.text((40,y+110),"Monitor film-3D FAIL finche forme/acting <85",fill=(255,120,120))
d.text((40,y+145),"Spinte: sculpt/strand in scena, governor unico,",fill=(220,220,255))
d.text((40,y+175),"tasti crea-video veri, aiuto asse debole, merge ok Mirko",fill=(220,220,255))
out=os.path.join(os.path.dirname(__file__),"prima-dopo.png"); img.save(out)
gate={"piano":p,"campi":campi,"livello_animazione":55.1,"obiettivo":100,
      "monitor_film3d":"FAIL","gate_supervisore":"PASS" if p["cartelle"]>50 else "FAIL"}
json.dump(gate,open(os.path.join(os.path.dirname(__file__),"gate.json"),"w"),ensure_ascii=False,indent=1)
print("OK",out)
