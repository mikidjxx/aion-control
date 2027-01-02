#!/usr/bin/env python3
"""DettagliGrafica2: amplificazione dettagli/grafica originale CPU per AION.
Multi-scala, microtexture materiale, rim direzionale, AO crease, grade 64-ish.
Nessun asset esterno. Input: frame v009 shapekey/dettaglio.
"""
import json, math, os, subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

ROOT=Path.home()/"workspace/your_files"
SRC=ROOT/"aion-qualita1-shapekey-dettaglio-v009-frames"
OUT=ROOT/"aion-dettagli-grafica2"; OUT.mkdir(exist_ok=True)

def arr(im): return np.asarray(im).astype(np.float32)/255.0
def img(a): return Image.fromarray((np.clip(a,0,1)*255).astype(np.uint8))
def blur(a,r):
    if a.ndim==3 and a.shape[2]==1: a=np.repeat(a,3,axis=2)
    return arr(img(a).filter(ImageFilter.GaussianBlur(r)))
def lum(a): return a@np.array([.2126,.7152,.0722],np.float32)
def sat_map(a):
    mx=a.max(2); mn=a.min(2); return np.where(mx>1e-6,(mx-mn)/np.maximum(mx,1e-6),0)

# microtexture fbm deterministica (value noise multi-ottava, tile-free)
def fbm(h,w,seed=7):
    rng=np.random.default_rng(seed); total=np.zeros((h,w),np.float32); amp=1.; norm=0.
    for cells in (6,12,24,48,96,192):
        g=rng.random((cells+1,cells+1)).astype(np.float32)
        small=Image.fromarray((g*255).astype(np.uint8)).resize((w,h),Image.BICUBIC)
        total+=(np.asarray(small).astype(np.float32)/255.0)*amp; norm+=amp; amp*=.55
    total/=norm; return (total-total.mean())/(total.std()+1e-6)

def enhance(a,t,tex,tex2):
    h,w,_=a.shape; L=lum(a); S=sat_map(a)
    # 1) piramide dettaglio 4 scale (Laplacian boost protetto alte luci)
    detail=np.zeros_like(a)
    for r,gain in ((1.2,.42),(2.5,.32),(5,.22),(11,.15)):
        detail += (a-blur(a,r))*gain
    protect=(1-np.clip((L-.82)/.18,0,1))[...,None]
    a=a+detail*protect
    # 2) microtexture per classe materiale: forte su saturi (pelo/criniera/lava), debole cielo scuro
    mat=np.clip(S*1.4,0,1)*np.clip(L*2.2,0,1)
    micro=(tex*.55+tex2*.45)
    a=a*(1+ (micro*.05*mat)[...,None])
    # strie anisotrope verticali pelo/criniera (texture stirata)
    streak=np.roll(tex,2,axis=0)*.5+tex*.5
    warm=np.clip((a[...,0]-a[...,2])*2.2,0,1)  # oro/pelo caldo
    a=a*(1+(streak*.05*warm*np.clip(L*2,0,1))[...,None])
    # 3) AO crease: scurisce valli locali, schiarisce creste (cavita')
    cavity=np.clip(blur(L[...,None],6)[...,0]-L,0,1)
    crest=np.clip(L-blur(L[...,None],6)[...,0],0,1)
    a=a*(1-cavity[...,None]*1.15)+crest[...,None]*.10
    # 4) rim direzionale da bordi: oro sinistra, rosso-viola destra
    gx=np.gradient(L,axis=1); edge=np.clip(np.abs(gx)*7,0,1)
    left=np.linspace(1,0,w,dtype=np.float32)[None,:]; right=1-left
    a[...,0]+=edge*(left*.16+right*.13); a[...,1]+=edge*left*.09; a[...,2]+=edge*right*.12
    # 5) grade: rolloff alte, split-tone ombre viola / luci oro, vibrance selettiva
    a=np.where(a>.78,.78+(a-.78)*.62,a)
    L2=lum(a); shadow=np.clip(1-L2*2,0,1)[...,None]; high=np.clip((L2-.55)*2,0,1)[...,None]
    a=a+shadow*np.array([.015,0,.035],np.float32)+high*np.array([.030,.012,-.018],np.float32)
    gray=lum(a)[...,None]; vib=1.16-np.clip(sat_map(a),0,1)[...,None]*.22
    a=gray+(a-gray)*vib
    # frena ciano Aion: dove B e G dominano R, desatura verso grigio-blu
    cyan=np.clip((np.minimum(a[...,1],a[...,2])-a[...,0])*2.4,0,1)[...,None]
    a=a*(1-cyan*.16)+gray*cyan*.16
    # 6) sweep luce calda animato + vignetta profondita'
    yy,xx=np.mgrid[0:h,0:w].astype(np.float32)
    cx=w*(.25+.5*t); sweep=np.exp(-((xx-cx)**2)/(2*(w*.34)**2))
    a=a*(1+(sweep*.07)[...,None])
    vig=1-.30*np.clip(((xx/w-.5)**2+(yy/h-.5)**2)*2.4,0,1)
    a=a*vig[...,None]
    # 7) braci animate (punti deterministici che salgono)
    rng=np.random.default_rng(42); n=42
    bx=rng.random(n)*w; by0=rng.random(n)*h; sp=.25+rng.random(n)*.6; ph=rng.random(n)
    for i in range(n):
        y=(by0[i]-t*h*sp[i])%h; x=bx[i]+math.sin((t+ph[i])*6.28)*6
        xi,yi=int(x),int(y); r=0
        a[max(0,yi-r):yi+r+1,max(0,xi-r):xi+r+1]+=np.array([.22,.10,.015],np.float32)
    return np.clip(a,0,1)

def metrics(a):
    L=lum(a); gy,gx=np.gradient(L)
    return dict(saturazione=float(sat_map(a).mean()),
                dettaglio_gradiente=float(np.sqrt(gx*gx+gy*gy).mean()),
                contrasto=float(L.std()),
                clipping_alte=float((a.max(2)>.985).mean()),
                luminanza=float(L.mean()))

def main():
    files=sorted(SRC.glob("f*.png"))[:12]
    assert len(files)==12, files
    first=arr(Image.open(files[0]).convert("RGB")); h,w,_=first.shape
    tex=fbm(h,w,7); tex2=fbm(h,w,19)
    frames=[]; before=[]; after=[]
    for i,f in enumerate(files):
        a=arr(Image.open(f).convert("RGB")); b=enhance(a,i/11,tex,tex2)
        before.append(metrics(a)); after.append(metrics(b)); frames.append(b)
        img(b).save(OUT/f"frame-{i:02d}.png")
    # prima/dopo stesso frame centrale
    mid=6; a0=arr(Image.open(files[mid]).convert("RGB"))
    pd=Image.new("RGB",(w*2,h)); pd.paste(img(a0),(0,0)); pd.paste(img(frames[mid]),(w,0))
    pd.save(OUT/"prima-dopo.png")
    # contact 6 frame dopo
    contact=Image.new("RGB",(w//2*3,h//2*2))
    for j,i in enumerate((0,2,4,6,8,11)):
        contact.paste(img(frames[i]).resize((w//2,h//2)),((j%3)*w//2,(j//3)*h//2))
    contact.save(OUT/"contact.png")
    # video 2s: 12 nativi pingpong -> 24 frame 12fps, output 24fps duplicazione dichiarata
    seq=frames+frames[-2:0:-1]
    for i,b in enumerate(seq): img(b).save(OUT/f"seq-{i:02d}.png")
    subprocess.run(["ffmpeg","-y","-framerate","12","-i",str(OUT/"seq-%02d.png"),
      "-vf","fps=24,scale=540:960:flags=lanczos,format=yuv420p","-c:v","libx264","-crf","18","-preset","medium",
      str(OUT/"proof-2s.mp4")],check=True,capture_output=True)
    diffs=[float(np.abs(seq[i]-seq[i-1]).mean()*255) for i in range(1,len(seq))]
    frozen=sum(1 for d in diffs if d<0.05)
    avg=lambda ms,k: float(np.mean([m[k] for m in ms]))
    gate={
      "benchmark_mecha_cat":{"saturazione":0.337,"dettaglio_gradiente":0.0562,"contrasto":0.155},
      "soglia_monitor_dettaglio":0.040,
      "prima":{k:avg(before,k) for k in before[0]},
      "dopo":{k:avg(after,k) for k in after[0]},
      "video":{"frame_nativi":12,"fps_nativi":12,"output_fps":24,"duplicazione_dichiarata":True,"upscale_dichiarato":"216x384 nativo -> 540x960 lanczos",
               "durata_s":round(len(seq)/12,3),"motion_medio":float(np.mean(diffs)),"frozen":int(frozen)},
      "identita":"Aion sx 1 dente oro, rivale dx solo occhio destro rosso, scala 1.615 (ereditata v009)",
    }
    gate["pass_pixel"]=bool(gate["dopo"]["dettaglio_gradiente"]>=0.040 and
        gate["dopo"]["saturazione"]>=0.30 and gate["dopo"]["contrasto"]>=0.14 and
        gate["dopo"]["clipping_alte"]<=0.08 and frozen==0)
    gate["monitor_semantico_film3d"]="FAIL: amplificazione dettagli/grafica su mesh primitive v009, non sculpt/acting nuovi"
    (OUT/"gate.json").write_text(json.dumps(gate,indent=2,ensure_ascii=False))
    print(json.dumps(gate,indent=2,ensure_ascii=False))
    for p in OUT.glob("seq-*.png"): p.unlink()
    for p in OUT.glob("frame-*.png"): p.unlink()

if __name__=="__main__": main()
