#!/usr/bin/env python3
"""GraficaSup5 - correzione colore superiore AION (originale, CPU, zero spend).
Pipeline: WB capped -> filmic S-curve -> vibrance selettiva -> split-tone
warm/cool -> protezione hue oro/rosso/teal -> contrasto locale (DoG) ->
unsharp mascherato -> bloom alte luci -> vignetta. Esporta LUT .cube 33
della parte puntuale per riuso motore (Godot/Blender/ffmpeg lut3d)."""
import json, colorsys
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

SRC = "workspace/your_files/aion-qualita1-shapekey-dettaglio-v009-dopo.png"
BENCH = "workspace/your_files/aion-monitor-qualita-benchmark/mecha-cat-1.jpg"
OUT = "workspace/your_files/aion-grafica-sup5-colori"

def load(p): return np.asarray(Image.open(p).convert("RGB")).astype(np.float32)/255.0
def save(a,p): Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8)).save(p)

def pointwise(x):
    # 1) white balance gray-world con cap (niente cast distruttivi)
    m = x.reshape(-1,3).mean(0); g = m.mean()
    gain = np.clip(g/np.maximum(m,1e-4), 0.92, 1.10)
    x = np.clip(x*gain, 0, 1)
    # 2) filmic S-curve morbida (spalle alte luci, neri profondi non schiacciati)
    x = np.clip(x + 0.16*np.sin((x-0.5)*np.pi)*x*(1-x)*2.2, 0, 1)
    lum = (x*np.array([.2126,.7152,.0722],np.float32)).sum(-1,keepdims=True)
    # 3) vibrance: satura di piu' i colori spenti, protegge i gia' saturi
    mx, mn = x.max(-1,keepdims=True), x.min(-1,keepdims=True)
    sat = (mx-mn)/np.maximum(mx,1e-4)
    x = np.clip(lum + (x-lum)*(1.0+0.50*(1-sat)), 0, 1)
    # 4) split-tone: ombre viola-blu arena, alte luci oro caldo
    lum = (x*np.array([.2126,.7152,.0722],np.float32)).sum(-1,keepdims=True)
    x = np.clip(x + (1-lum)**2*np.array([-.010,-.004,.030],np.float32)
                  + lum**2*np.array([.022,.008,-.012],np.float32), 0, 1)
    # 5) protezione/boost selettivo hue: oro, rosso occhio, teal Aion
    r,g2,b = x[...,0],x[...,1],x[...,2]
    gold = np.clip((r-b)*2.2,0,1)*np.clip((g2-b)*2.0,0,1)
    red  = np.clip((r-g2)*2.4,0,1)*np.clip((r-b)*2.4,0,1)
    teal = np.clip((g2-r)*2.0,0,1)*np.clip((b-r)*1.6,0,1)
    x[...,0] = np.clip(r + gold*.05 + red*.07 - teal*.02, 0, 1)
    x[...,1] = np.clip(g2 + gold*.025 + teal*.03, 0, 1)
    x[...,2] = np.clip(b - gold*.04 - red*.03 + teal*.028, 0, 1)
    # 6) pelo rivale: grigi caldi (desaturati medi -> tinta marrone calda)
    mx, mn = x.max(-1), x.min(-1); s=(mx-mn)/np.maximum(mx,1e-4)
    warm = np.clip(1-s*3.2,0,1)*np.clip(1-np.abs(mx-.45)*2.2,0,1)
    x[...,0]=np.clip(x[...,0]+warm*.028,0,1); x[...,2]=np.clip(x[...,2]-warm*.022,0,1)
    return x

def spatial(x):
    img = Image.fromarray((np.clip(x,0,1)*255).astype(np.uint8))
    # contrasto locale DoG (dettaglio senza aloni forti)
    blur = np.asarray(img.filter(ImageFilter.GaussianBlur(6))).astype(np.float32)/255
    x = np.clip(x + (x-blur)*0.45, 0, 1)
    # unsharp mascherato sulle alte frequenze
    img = Image.fromarray((x*255).astype(np.uint8))
    sharp = np.asarray(img.filter(ImageFilter.UnsharpMask(2,115,2))).astype(np.float32)/255
    x = np.clip(x*0.62+sharp*0.38, 0, 1)
    # bloom alte luci (luna, occhi, lava)
    lum = (x*np.array([.2126,.7152,.0722],np.float32)).sum(-1)
    hi = np.clip((lum-.72)/.28,0,1)**2
    glow = Image.fromarray((x*hi[...,None]*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14))
    x = np.clip(x + np.asarray(glow).astype(np.float32)/255*0.55, 0, 1)
    # vignetta cinematografica leggera
    h,w = lum.shape; yy,xx = np.mgrid[0:h,0:w]
    d = np.sqrt(((xx-w/2)/(w*.72))**2+((yy-h/2)/(h*.72))**2)
    x = np.clip(x*(1-0.22*np.clip(d-.55,0,1)**2)[...,None], 0, 1)
    return x

def metrics(x):
    mx,mn = x.max(-1),x.min(-1)
    sat = float(((mx-mn)/np.maximum(mx,1e-4)).mean())
    lum = (x*np.array([.2126,.7152,.0722],np.float32)).sum(-1)
    grad = float(np.abs(np.gradient(lum,axis=0)).mean()+np.abs(np.gradient(lum,axis=1)).mean())/2
    return dict(saturazione=round(sat,4), dettaglio_gradiente=round(grad,4),
                contrasto_std=round(float(lum.std()),4),
                clipping_alte_pct=round(float((lum>.985).mean()*100),3),
                clipping_basse_pct=round(float((lum<.015).mean()*100),3),
                media_rgb=[round(float(v),4) for v in x.reshape(-1,3).mean(0)])

def main():
    src, bench = load(SRC), load(BENCH)
    dopo = spatial(pointwise(src.copy()))
    save(dopo, OUT+"-dopo.png")
    # prima/dopo stessa dimensione con etichette
    a,b = Image.open(SRC).convert("RGB"), Image.fromarray((dopo*255).astype(np.uint8))
    sheet = Image.new("RGB",(a.width*2+12,a.height+44),(16,14,32))
    sheet.paste(a,(0,44)); sheet.paste(b,(a.width+12,44))
    d=ImageDraw.Draw(sheet); d.text((14,12),"PRIMA - render v009 slavato",fill=(255,220,120))
    d.text((a.width+26,12),"DOPO - GraficaSup5 colori/filtri",fill=(140,255,190))
    sheet.save(OUT+"-prima-dopo.png")
    # scopes: istogrammi RGB prima/dopo
    sc = Image.new("RGB",(720,360),(14,12,28)); dr=ImageDraw.Draw(sc)
    for i,(im,lab) in enumerate([(src,"PRIMA"),(dopo,"DOPO")]):
        dr.text((20+i*360,10),lab,fill=(255,255,255))
        for c,col in enumerate([(255,90,90),(90,255,140),(110,160,255)]):
            hist,_=np.histogram(im[...,c],bins=64,range=(0,1)); hist=hist/max(hist.max(),1)
            pts=[(20+i*360+j*5,330-h*280) for j,h in enumerate(hist)]
            dr.line(pts,fill=col,width=2)
    sc.save(OUT+"-scopes.png")
    # LUT .cube 33 della parte puntuale (riuso motore)
    n=33; ax=np.linspace(0,1,n)
    bb,gg,rr=np.meshgrid(ax,ax,ax,indexing="ij")
    lut=pointwise(np.stack([rr,gg,bb],-1).reshape(-1,3).copy())
    with open(OUT+"-aion.cube","w") as f:
        f.write('TITLE "AION GraficaSup5"\nLUT_3D_SIZE 33\n')
        for v in lut: f.write(f"{v[0]:.6f} {v[1]:.6f} {v[2]:.6f}\n")
    mp,md,mb = metrics(src),metrics(dopo),metrics(bench)
    gate = dict(prima=mp,dopo=md,benchmark_mecha_cat=mb,
        soglie=dict(saturazione_min=0.30,dettaglio_min=0.025,contrasto_min=0.14,clipping_alte_max_pct=2.0),
        pass_pixel=bool(md["saturazione"]>=0.30 and md["dettaglio_gradiente"]>=0.025
                        and md["contrasto_std"]>=0.14 and md["clipping_alte_pct"]<=2.0),
        nota="Gate colore/filtri; semantico film-3D resta FAIL finche mesh/acting non salgono (monitor).")
    json.dump(gate,open(OUT+"-gate.json","w"),indent=2,ensure_ascii=False)
    print(json.dumps(gate,indent=2,ensure_ascii=False))

if __name__=="__main__": main()
