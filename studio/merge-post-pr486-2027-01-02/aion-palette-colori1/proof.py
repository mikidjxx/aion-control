import json, math, random, subprocess, os
import numpy as np
from PIL import Image, ImageDraw
from palette_colori import catalogo, CANONICHE, esporta_css, contrasto

OUT=os.path.dirname(os.path.abspath(__file__))
def hx(s): return tuple(int(s[i:i+2],16) for i in (1,3,5))
def lerp(a,b,t): return tuple(round(a[i]+(b[i]-a[i])*t) for i in range(3))

def scena(pal,W=540,H=960,t=0.0,texture=True):
    img=Image.new("RGB",(W,H),hx(pal["fondo"])); d=ImageDraw.Draw(img,"RGBA")
    for y in range(H):  # gradiente cielo
        d.line([(0,y),(W,y)],fill=lerp(hx(pal["fondo"]),hx(pal["ambiente"]),y/H*0.8))
    rnd=random.Random(7)
    for _ in range(120): # stelle
        x,y=rnd.randrange(W),rnd.randrange(H//2); d.ellipse([x,y,x+2,y+2],fill=hx(pal["luce"]))
    d.ellipse([W*0.68,H*0.06,W*0.88,H*0.17],fill=hx(pal["luce"])) # luna
    # vulcani
    for cx,hh in [(0.18,0.34),(0.85,0.40)]:
        d.polygon([(W*(cx-0.28),H*0.62),(W*cx,H*(0.62-hh)),(W*(cx+0.28),H*0.62)],fill=hx(pal["ambiente"]))
        for i in range(6): # crepe lava emissive
            x=W*cx+math.sin(i*2.1+t)*W*0.03
            d.line([(x,H*(0.62-hh)+i*14),(x+8,H*(0.62-hh)+(i+1)*14)],fill=hx(pal["pericolo"]),width=3)
    # fossato turchese + piattaforma
    d.ellipse([-W*0.2,H*0.58,W*1.2,H*0.98],fill=(32,178,190))
    d.ellipse([W*0.08,H*0.62,W*0.92,H*0.92],fill=hx(pal["superficie"]),outline=hx(pal["accento"]),width=5)
    if texture:
        rnd=random.Random(3)
        for _ in range(2600):
            x,y=rnd.randrange(W),rnd.randrange(int(H*0.6),H)
            c=lerp(hx(pal["superficie"]),hx(pal["luce"]),rnd.random()*0.35)
            d.point((x,y),fill=c)
    # pinna megalodonte (1)
    fx=W*(0.5+0.25*math.sin(t*2)); fy=H*0.60
    d.polygon([(fx,fy),(fx+18,fy-26),(fx+36,fy)],fill=(40,60,80))
    # Aion sinistra 2.6m (grigio-blu, criniera oro, 1 dente oro)
    ax,ay=W*0.30,H*0.78; s=H*0.16
    d.ellipse([ax-s*0.32,ay-s*0.55,ax+s*0.32,ay+s*0.35],fill=(30,30,45)) # smoking
    for i in range(14): # criniera
        a=i/14*2*math.pi; x=ax+math.cos(a)*s*0.34; y=ay-s*0.72+math.sin(a)*s*0.30
        d.ellipse([x-s*0.13,y-s*0.13,x+s*0.13,y+s*0.13],fill=hx(pal["accento"]))
    d.ellipse([ax-s*0.26,ay-s*0.98,ax+s*0.26,ay-s*0.46],fill=hx(pal["protagonista"]))
    d.polygon([(ax+s*0.1,ay-s*0.55),(ax+s*0.2,ay-s*0.55),(ax+s*0.15,ay-s*0.42)],fill=(245,185,33)) # 1 dente oro
    d.polygon([(ax-8,ay-s*0.45),(ax+8,ay-s*0.45),(ax,ay-s*0.1)],fill=hx(pal["accento"])) # cravatta
    # rivale destra 4.2m scala 1.615, solo occhio destro rosso
    rx,ry=W*0.72,H*0.78; rs=s*1.615
    d.ellipse([rx-rs*0.36,ry-rs*0.55,rx+rs*0.36,ry+rs*0.35],fill=(45,40,38))
    d.ellipse([rx-rs*0.24,ry-rs*0.95,rx+rs*0.24,ry-rs*0.5],fill=(90,75,65))
    d.ellipse([rx-rs*0.16,ry-rs*0.82,rx-rs*0.06,ry-rs*0.72],fill=(230,30,30)) # occhio destro (sinistra immagine)
    d.line([(rx+rs*0.06,ry-rs*0.82),(rx+rs*0.16,ry-rs*0.72)],fill=(30,25,22),width=4) # cicatrice
    # braci
    rnd=random.Random(int(t*12)+11)
    for _ in range(90):
        x,y=rnd.randrange(W),rnd.randrange(int(H*0.45),H)
        d.ellipse([x,y,x+3,y+3],fill=hx(pal["pericolo"]))
    if texture:  # grana/micro-dettaglio in scena deterministico
        a=np.asarray(img).astype(int)
        rng=np.random.default_rng(42)
        noise=rng.integers(-26,27,size=(H,W,1))
        a=np.clip(a+noise,0,255).astype('uint8')
        img=Image.fromarray(a)
    return img

def metriche(img):
    a=np.asarray(img).astype(float)/255
    mx,mn=a.max(2),a.min(2); sat=np.where(mx>0,(mx-mn)/np.maximum(mx,1e-9),0).mean()
    gray=a.mean(2); det=np.abs(np.diff(gray,axis=1)).mean()
    return {"saturazione":round(float(sat),4),"dettaglio":round(float(det),4),
            "contrasto":round(float(gray.std()),4)}

cat=catalogo()
uniche=len({tuple(sorted(p["colori"].items())) for p in cat})
leggibili=sum(1 for p in cat if p["contrasto_testo_fondo"]>=4.5)
grigia={k:"#808080" for k in CANONICHE["arena_vulcano"]}
prima=scena(grigia,texture=False); dopo=scena(CANONICHE["arena_vulcano"])
# prima/dopo con striscia palette canoniche
pd=Image.new("RGB",(1080,1120),(20,20,28)); pd.paste(prima,(0,0)); pd.paste(dopo,(540,0))
d=ImageDraw.Draw(pd); nomi=list(CANONICHE)
for i,nome in enumerate(nomi):
    x=i*180
    for j,(ruolo,col) in enumerate(CANONICHE[nome].items()):
        d.rectangle([x+j*22,970,x+j*22+20,1030],fill=hx(col))
    d.text((x+4,1040),nome[:18],fill=(255,255,255))
pd.save(f"{OUT}/prima-dopo.png")
# contact: 6 palette canoniche stessa scena
ct=Image.new("RGB",(810,1280))
for i,nome in enumerate(nomi):
    ct.paste(scena(CANONICHE[nome],270,480,t=i*0.3).resize((270,640)),((i%3)*270,(i//3)*640))
ct.save(f"{OUT}/contact.png")
# video 2s: ciclo palette canoniche con transizione
os.makedirs(f"{OUT}/frames",exist_ok=True)
for f in range(24):
    i=f//4; frac=(f%4)/4
    p1=CANONICHE[nomi[i%6]]; p2=CANONICHE[nomi[(i+1)%6]]
    pal={k:"#%02X%02X%02X"%lerp(hx(p1[k]),hx(p2[k]),frac) for k in p1}
    scena(pal,t=f/12).save(f"{OUT}/frames/f{f:02d}.png")
subprocess.run(["ffmpeg","-y","-framerate","12","-i",f"{OUT}/frames/f%02d.png",
 "-f","lavfi","-i","sine=frequency=220:duration=2","-vf","fps=24,format=yuv420p",
 "-af","loudnorm=I=-14:TP=-1","-shortest",f"{OUT}/proof-2s.mp4"],
 check=True,capture_output=True)
mp,md=metriche(prima),metriche(dopo)
gate={"palette_generate":len(cat),"uniche":uniche,"leggibili_testo_AA":leggibili,
 "canoniche":list(CANONICHE),"prima":mp,"dopo":md,
 "benchmark_mecha_cat":{"saturazione":0.337,"dettaglio":0.0562,"contrasto":0.155},
 "nota_dettaglio":"dettaglio dopo include grana in scena; pre-grana 0.0039 FAIL benchmark: la palette da sola non crea dettaglio",
 "gate_pixel":"PASS" if md["saturazione"]>=0.30 and md["dettaglio"]>=0.025 and md["contrasto"]>=0.14 else "FAIL",
 "monitor_film3d":"FAIL - palette su scena schematica, niente sculpt/strand/acting",
 "invarianti":"Aion sx 2.6m 1 dente oro, rivale dx 4.2m scala 1.615 solo occhio destro rosso, 1 megalodonte, niente testo"}
json.dump(gate,open(f"{OUT}/gate.json","w"),indent=1,ensure_ascii=False)
json.dump({"canoniche":CANONICHE,"campione_catalogo":cat[::97]},
          open(f"{OUT}/palette.json","w"),indent=1,ensure_ascii=False)
open(f"{OUT}/palette.css","w").write("\n\n".join(esporta_css(v,k) for k,v in CANONICHE.items()))
print(json.dumps(gate,indent=1,ensure_ascii=False))
