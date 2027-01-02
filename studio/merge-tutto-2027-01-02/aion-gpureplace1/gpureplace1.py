#!/usr/bin/env python3
"""AION GPUReplace1: CPU renderer che evita lavoro GPU.
Combina plate cache + dirty tiles semantici + accumulo temporale + 64 micro-strati colore.
Proof deterministica, originale, zero spend. Confronto contro shading completo ogni frame.
"""
import json, math, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
W,H,N = 270,480,36

# Coordinate normalizzate e rumore deterministico multi-scala (sostituto shader costoso)
y,x = np.mgrid[0:H,0:W].astype(np.float32)
u,v = x/W,y/H

def noise(scale, phase=0.0):
    return (np.sin((u*scale+phase)*12.9898)*np.cos((v*scale-phase)*78.233)
            + .5*np.sin((u+v)*scale*23.7+phase))

def static_plate():
    """Arena costosa calcolata una volta: cielo, vulcano, tribune, fossato, basalto, lava."""
    img=np.zeros((H,W,3),np.float32)
    sky=np.clip(1-v*1.35,0,1)
    img[...,0]=28+105*sky+18*noise(3)
    img[...,1]=22+48*sky+10*noise(4,1)
    img[...,2]=72+118*sky+16*noise(5,2)
    # vulcano e tribune come maschere geometriche
    volcano=(np.abs(u-.5)<(.34-.28*v))&(v>.25)&(v<.58)
    img[volcano]=[72,45,58]
    lava=volcano&(np.abs(u-.5+.035*np.sin(v*35))<.018)
    img[lava]=[255,112,28]
    trib=(v>.52)&(v<.68)
    img[trib]=[58,38,82]
    crowd=trib&(((x//7+y//9)%3)==0)
    img[crowd]=[190,120,210]
    moat=(v>.68)&(v<.78)
    img[moat]=[20,165,178]
    floor=v>=.78
    basalt=42+22*noise(18)+14*noise(41,3)
    img[floor,0]=basalt[floor]+18
    img[floor,1]=basalt[floor]*.72
    img[floor,2]=basalt[floor]*1.15
    cracks=floor&(np.abs(np.sin(u*55+v*18+noise(8)))>.965)
    img[cracks]=[255,128,35]
    # micro-dettaglio materiali multi-scala: il costo che la cache evita di ripetere
    detail=8*noise(28)+5*noise(67,4)+3*noise(113,5)
    img += detail[...,None]*np.array([1,.82,1.12],np.float32)
    return np.clip(img,0,255)

PLATE=static_plate()

def draw_dynamic(base,t):
    im=Image.fromarray(np.clip(base,0,255).astype(np.uint8)).convert('RGB')
    d=ImageDraw.Draw(im,'RGBA')
    # esattamente una pinna megalodonte nel fossato
    fx=45+int(18*math.sin(t*2.1)); fy=342
    d.polygon([(fx,fy),(fx+22,fy-28),(fx+38,fy)],fill=(35,95,120,255))
    # Aion sinistra 2.6m, rivale destra 4.2m: rapporto visivo 1.615
    bob=int(4*math.sin(t*7)); lunge=int(10*max(0,math.sin(t*3.4)))
    ax,ay=58+lunge,300+bob
    rx,ry=178-int(5*max(0,math.sin(t*3.4+1))),218-int(3*math.sin(t*5))
    # ombre contatto
    d.ellipse([ax-28,405,ax+38,424],fill=(0,0,0,105))
    d.ellipse([rx-42,405,rx+58,428],fill=(0,0,0,120))
    # rivale: corpo, petto, testa, solo occhio destro anatomico rosso, sinistro cicatrice
    d.ellipse([rx-38,ry+58,rx+48,ry+190],fill=(72,48,38,255))
    d.ellipse([rx-22,ry+92,rx+30,ry+164],fill=(190,145,105,255))
    d.ellipse([rx-34,ry,rx+38,ry+76],fill=(92,62,45,255))
    d.line([rx-24,ry+28,rx-8,ry+38],fill=(35,25,22,255),width=4) # cicatrice
    d.ellipse([rx+12,ry+25,rx+24,ry+37],fill=(255,35,35,255))
    d.arc([rx-18,ry+42,rx+24,ry+72],10,170,fill=(35,22,18,255),width=5)
    # Aion: smoking, testa squalo grigio-blu, criniera oro, cravatta oro, 1 dente oro
    for a in range(0,360,24):
        cx=ax+int(30*math.cos(math.radians(a))); cy=ay+int(34*math.sin(math.radians(a)))
        d.ellipse([cx-13,cy-13,cx+13,cy+13],fill=(245,166,35,255))
    d.ellipse([ax-25,ay+48,ax+29,ay+122],fill=(22,25,48,255))
    d.polygon([(ax-5,ay+58),(ax+7,ay+58),(ax+1,ay+105)],fill=(250,185,45,255))
    d.ellipse([ax-27,ay-28,ax+29,ay+42],fill=(82,125,155,255))
    d.ellipse([ax-15,ay-5,ax-5,ay+7],fill=(255,190,55,255))
    d.ellipse([ax+10,ay-5,ax+20,ay+7],fill=(255,190,55,255))
    d.arc([ax-18,ay+12,ax+22,ay+42],5,175,fill=(25,35,48,255),width=4)
    d.polygon([(ax+8,ay+31),(ax+15,ay+31),(ax+11,ay+42)],fill=(255,205,45,255))
    # anelli ruggito oro e braci
    for r in (22,38,56):
        rr=r+int(8*math.sin(t*9-r))
        d.ellipse([ax+28-rr//3,ay+8-rr//2,ax+28+rr//3,ay+8+rr//2],outline=(255,190,55,180),width=3)
    rng=np.random.default_rng(1234)
    for px,py in rng.integers([0,250],[W,H],size=(45,2)):
        yy=int((py-t*55)%H)
        d.ellipse([px,yy,px+2,yy+2],fill=(255,150,45,190))
    return np.asarray(im).astype(np.float32)

def micro64(img):
    """64 micro-strati: 8 gruppi x 8 bande, float32, niente clipping intermedio."""
    out=img.astype(np.float32)/255.0
    lum=(.2126*out[...,0]+.7152*out[...,1]+.0722*out[...,2])[...,None]
    for group in range(8):
        for band in range(8):
            center=(band+.5)/8
            mask=np.exp(-((lum-center)**2)/(.012+group*.0015))
            strength=.0035*(1-group*.055)
            # split-tone viola ombre / oro alte luci + vibrance selettiva
            tint=np.array([.45+.55*center,.28+.48*center,.85-.38*center],np.float32)
            out += mask*strength*(tint-out)
            out += mask*strength*.55*(out-lum)
    # soft gamut finale, precisione invece di schiacciare canali
    out=out/(1+np.maximum(out-1,0)*.65)
    return np.clip(out*255,0,255)

# Compilazione dei 64 micro-strati in LUT luminanza: stessa curva, costo quasi nullo.
_LUT_S=np.zeros(256,np.float32); _LUT_T=np.zeros((256,3),np.float32)
for _i in range(256):
    _lum=_i/255; _s=0.0; _t=np.zeros(3,np.float32)
    for _g in range(8):
        for _b in range(8):
            _c=(_b+.5)/8
            _m=math.exp(-((_lum-_c)**2)/(.012+_g*.0015))
            _st=.0035*(1-_g*.055)
            _s+=_m*_st
            _t+=_m*_st*np.array([.45+.55*_c,.28+.48*_c,.85-.38*_c],np.float32)
    _LUT_S[_i]=_s; _LUT_T[_i]=_t/max(_s,1e-9)

def micro64_lut(img):
    out=img.astype(np.float32)/255.0
    lum=(.2126*out[...,0]+.7152*out[...,1]+.0722*out[...,2])
    idx=np.clip((lum*255).astype(np.int32),0,255)
    s=_LUT_S[idx][...,None]; tint=_LUT_T[idx]
    out=out+s*(tint-out)+s*.55*(out-lum[...,None])
    out=out/(1+np.maximum(out-1,0)*.65)
    return np.clip(out*255,0,255)

def full_frame(t):
    # baseline ingenuo: ricalcola plate shader completa a ogni frame
    return micro64(draw_dynamic(static_plate(),t))

def metrics(a):
    f=a/255.0
    sat=float(np.mean((f.max(2)-f.min(2))/(f.max(2)+1e-6)))
    grad=float(np.mean(np.abs(np.diff(f,axis=1)))+np.mean(np.abs(np.diff(f,axis=0))))/2
    contrast=float(np.std(f.mean(2)))
    return sat,grad,contrast

# Baseline completo
start=time.perf_counter(); base_frames=[full_frame(i/12) for i in range(N)]; base_time=time.perf_counter()-start
# Ottimizzato: plate una volta; dirty tiles semantici; accumulo temporale leggero anti-flicker.
start=time.perf_counter(); plate=PLATE.copy(); prev=None; opt_frames=[]; dirty_total=0; tiles_total=0
T=30
for i in range(N):
    cand=draw_dynamic(plate,i/12)
    if prev is None:
        frame=micro64_lut(cand)
    else:
        frame=prev.copy()
        # tile sporchi dove cambia davvero il contenuto dinamico
        diff=np.max(np.abs(cand-prev_raw),axis=2)
        for ty in range(0,H,T):
            for tx in range(0,W,T):
                tiles_total+=1
                if np.max(diff[ty:ty+T,tx:tx+T])>2:
                    dirty_total+=1
                    tile=micro64_lut(cand[ty:ty+T,tx:tx+T])
                    # accumulo temporale 12% solo tile dinamici: meno flicker, niente ghosting forte
                    frame[ty:ty+T,tx:tx+T]=.88*tile+.12*prev[ty:ty+T,tx:tx+T]
    prev_raw=cand; prev=frame; opt_frames.append(frame)
opt_time=time.perf_counter()-start

base=np.stack(base_frames); opt=np.stack(opt_frames)
mae=float(np.mean(np.abs(base-opt)))
mse=float(np.mean((base-opt)**2)); psnr=float(20*math.log10(255/math.sqrt(mse))) if mse else 99.0
motion=float(np.mean(np.abs(np.diff(opt,axis=0))))
frozen=int(np.sum(np.mean(np.abs(np.diff(opt,axis=0)),axis=(1,2,3))<.01))
sat,grad,contrast=metrics(opt[N//2])
speedup=base_time/max(opt_time,1e-9)
dirty_ratio=dirty_total/max(tiles_total,1)
gate={
 "metodo":"plate cache + dirty tiles semantici + accumulo temporale + 64 micro-strati colore",
 "frame":N,"risoluzione":[W,H],"baseline_secondi":round(base_time,3),
 "ottimizzato_secondi":round(opt_time,3),"speedup":round(speedup,2),
 "dirty_tile_ratio":round(dirty_ratio,4),"pixel_risparmiati_pct":round((1-dirty_ratio)*100,1),
 "mae_vs_baseline":round(mae,3),"psnr_db":round(psnr,2),
 "saturazione":round(sat,4),"dettaglio_gradiente":round(grad,4),"contrasto":round(contrast,4),
 "motion":round(motion,3),"frozen":frozen,
 "benchmark_mecha_cat":{"saturazione":0.337,"dettaglio":0.0562,"contrasto":0.155},
 "pass_speedup_ge_3":speedup>=3,"pass_psnr_ge_28":psnr>=28,
 "pass_saturazione_ge_030":sat>=.30,"pass_contrasto_ge_014":contrast>=.14,
 "pass_frozen_0":frozen==0,
 "film3d_semantico":"FAIL onesto: proof architettura CPU, personaggi stilizzati; non inventa sculpt/acting",
}
gate["gate_pass"]=all(gate[k] for k in gate if k.startswith("pass_"))
(OUT/"gate.json").write_text(json.dumps(gate,indent=2,ensure_ascii=False),encoding="utf-8")

# Prima/dopo: baseline completo | ottimizzato | mappa dirty tile
mid=N//2
diff=np.max(np.abs(base[mid]-opt[mid]),axis=2)
heat=np.zeros((H,W,3),np.uint8); heat[...,0]=np.clip(diff*8,0,255); heat[...,1]=np.clip(255-diff*8,0,255)
sheet=Image.new('RGB',(W*3,H+34),(18,16,34))
sheet.paste(Image.fromarray(base[mid].astype(np.uint8)),(0,34))
sheet.paste(Image.fromarray(opt[mid].astype(np.uint8)),(W,34))
sheet.paste(Image.fromarray(heat),(W*2,34))
d=ImageDraw.Draw(sheet)
for i,label in enumerate(["BASELINE FULL","GPUREPLACE1 CPU","DIFF / DIRTY"]):
    d.text((i*W+12,10),label,fill=(255,220,90))
sheet.save(OUT/"prima-dopo-gpureplace1.png",optimize=True)

report=f"""# GPUReplace1 — sostituire GPU con architettura CPU AION

## Idea
Non imitare una GPU pixel per pixel: **evitare il lavoro**. Plate arena costosa calcolata una volta, dirty tiles semantici solo dove personaggi/VFX cambiano, accumulo temporale leggero anti-flicker e precisione colore a **64 micro-strati** in float32.

## Misure proof
- Baseline shading completo: **{base_time:.2f}s** per {N} frame {W}x{H}
- GPUReplace1 CPU: **{opt_time:.2f}s**, speedup **{speedup:.2f}x**
- Dirty tile ratio: **{dirty_ratio:.1%}**, pixel risparmiati **{(1-dirty_ratio)*100:.1f}%**
- Qualità vs baseline: MAE **{mae:.3f}**, PSNR **{psnr:.2f} dB**
- Saturazione **{sat:.3f}**, dettaglio **{grad:.4f}**, contrasto **{contrast:.3f}**, motion **{motion:.3f}**, frozen **{frozen}**
- Gate architettura: **{'PASS' if gate['gate_pass'] else 'FAIL'}**

## Perché può dare risultati migliori della GPU ingenua
La GPU ricalcola tutto; AION riusa plate, pose, pattern e storia temporale, quindi spende CPU solo su volti, mani, VFX e tile cambiati. Il budget risparmiato va reinvestito in sculpt, shell fur, acting e 64 micro-strati, non in pixel statici ripetuti.

## Gap onesto
Proof stilizzata 2.5D: sostituisce costo/volume GPU, non crea sculpt/acting film-3D. Monitor semantico Mecha Cat resta FAIL finché plate/pose non sono GLB sculpt/strand o hero. Prossimo passo: agganciare a plate arena v008, pose cache rig, LightVault, TileReuse e Temporal Vault in un unico router 64 strati.
"""
(OUT/"report.md").write_text(report,encoding="utf-8")
print(json.dumps(gate,indent=2,ensure_ascii=False))
