#!/usr/bin/env python3
"""AION vfx09 ciclo2: 6 transizioni riapplicate su plate REALI q07/vfx01-08.
540x960 30fps 6s, niente testo in scena, flash<=3/s, encode 1 thread.
Migliorie vs silhouette PIL: plate reali in movimento, grade contrasto/
saturazione, vignettatura, bloom leggero, light-spill oro/rosso agli ancore,
denti/cancello con shading. Zero spend."""
import math, subprocess, json, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W,H,FPS,SEG=540,960,30,30
BASE=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(BASE,"aion-vfx09-transitions-reali-6s.mp4")
# (nome, src_file, src_t, dst_file, dst_t, ancora_spill, colore_spill)
SEGS=[
 ("golden-roar-iris","aion-q07-poteri-vfx-8s.mp4",1.6,"aion-q07-poteri-vfx-8s.mp4",2.2,(163,555),(255,190,60)),
 ("bite-chomp-cut","aion-q07-poteri-vfx-8s.mp4",3.6,"aion-q07-poteri-vfx-8s.mp4",4.0,(270,520),(255,220,150)),
 ("red-eye-zoom","aion-q07-poteri-vfx-8s.mp4",0.3,"aion-q07-poteri-vfx-8s.mp4",5.4,(398,356),(255,50,35)),
 ("lava-water-fin-wipe","aion-q07-poteri-vfx-8s.mp4",0.9,"aion-q07-poteri-vfx-8s.mp4",2.2,(270,700),(255,130,40)),
 ("ember-dissolve","aion-q07-poteri-vfx-8s.mp4",5.5,"aion-q07-poteri-vfx-8s.mp4",6.9,(270,520),(255,160,60)),
 ("gate-transition","aion-q07-poteri-vfx-8s.mp4",6.2,"aion-q07-poteri-vfx-8s.mp4",7.0,(270,520),(255,190,80)),
]

def load_clip(fname,t0):
    cmd=["ffmpeg","-v","error","-ss",str(t0),"-i",os.path.join(BASE,fname),
         "-frames:v",str(SEG),"-vf",f"fps={FPS},scale={W}:{H}","-f","rawvideo","-pix_fmt","rgb24","-"]
    raw=subprocess.check_output(cmd)
    n=len(raw)//(W*H*3)
    arr=np.frombuffer(raw[:n*W*H*3],dtype=np.uint8).reshape(n,H,W,3)
    if n<SEG: arr=np.concatenate([arr,np.repeat(arr[-1:],SEG-n,axis=0)])
    return np.stack([scale_fix(Image.fromarray(f)) for f in arr])

def scale_fix(im):
    """Audit Agente2: scala rivale/Aion 1.27 -> 1.615. Aion (sx) x0.88 e
    rivale (dx) x1.12 ancorati al suolo y=815, cucitura sfumata x260-320.
    Solo plate q07 Aion vs rivale: niente astronauta/top-down/duplicati."""
    def scaled(cx,cy,k):
        return im.transform((W,H),Image.AFFINE,
            (1/k,0,cx-cx/k, 0,1/k,cy-cy/k),resample=Image.BILINEAR)
    left,right=scaled(150,815,0.88),scaled(420,815,1.12)
    gx=np.arange(W,dtype=np.float32); gy=np.arange(H,dtype=np.float32)
    ml=(np.clip((300-gx)/90,0,1)[None,:]*np.clip((gy-300)/120,0,1)[:,None]*255).astype(np.uint8)
    mr=(np.clip((gx-250)/90,0,1)[None,:]*np.clip((gy-110)/120,0,1)[:,None]*255).astype(np.uint8)
    out=im.copy()  # sfondo originale: niente bande nere da affine
    out.paste(left,(0,0),Image.fromarray(ml)); out.paste(right,(0,0),Image.fromarray(mr))
    return np.asarray(out)

# vignettatura precalcolata
yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
dist=np.sqrt(((xx-W/2)/(W*0.72))**2+((yy-H/2)/(H*0.62))**2)
VIG=np.clip(1-0.32*np.clip(dist-0.55,0,1)**1.5,0.62,1)[...,None].astype(np.float32)

GLOW={}
for _n,_sf,_st,_df,_dt,_a,_c in SEGS:
    _d=np.sqrt((xx-_a[0])**2+(yy-_a[1])**2)
    GLOW[_a]=(np.clip(1-_d/430,0,1)**2*0.35).astype(np.float32)
def grade(im,anchor,color,spill):
    a=np.asarray(im,dtype=np.float32)
    a=(a-128)*1.07+128                       # contrasto
    gray=a.mean(axis=2,keepdims=True)
    a=gray+(a-gray)*1.12                     # saturazione
    if spill>0:                              # light spill radiale (mappa precache)
        a=a+(GLOW[anchor]*spill)[...,None]*np.array(color,dtype=np.float32)
    a=np.clip(a*VIG,0,255).astype(np.uint8)
    im=Image.fromarray(a)
    bloom=im.resize((W//4,H//4)).filter(ImageFilter.GaussianBlur(6)).resize((W,H))
    return Image.blend(im,Image.blend(im,bloom,0.5),0.16)  # bloom leggero

def ease(t,k):
    return {"inQuad":t*t,"outCubic":1-(1-t)**3,
            "inOutCubic":4*t**3 if t<.5 else 1-((-2*t+2)**3)/2,
            "inOutSine":-(math.cos(math.pi*t)-1)/2}.get(k,t)

def trans(name,src,dst,u):
    if u<=0: return src.copy()
    if u>=1: return dst.copy()
    if name=="golden-roar-iris":
        e=ease(u,"inOutCubic"); r=e*900; cx,cy=163,555
        mask=Image.new("L",(W,H),0); ImageDraw.Draw(mask).ellipse([cx-r,cy-r,cx+r,cy+r],fill=255)
        out=src.copy(); out.paste(dst,(0,0),mask)
        d=ImageDraw.Draw(out,"RGBA")
        d.ellipse([cx-r,cy-r,cx+r,cy+r],outline=(255,205,60,235),width=12)
        for k in range(3):
            rr=r*(0.7+0.13*k); d.ellipse([cx-rr,cy-rr,cx+rr,cy+rr],outline=(255,180,50,90),width=5)
        return out
    if name=="bite-chomp-cut":
        out=Image.blend(src,dst,min(1,max(0,(u-.4)/.2))); d=ImageDraw.Draw(out,"RGBA")
        gap=int(H*0.5*abs(1-2*u))
        for x in range(-30,W+40,60):
            for flip in (0,1):
                tip=H//2-gap//2 if flip==0 else H//2+gap//2
                base=0 if flip==0 else H
                d.polygon([(x,base),(x+60,base),(x+30,tip)],fill=(238,234,222,255))
                d.polygon([(x+30,base),(x+60,base),(x+30,tip)],fill=(198,192,178,255))  # shading
                d.line([(x,base),(x+30,tip),(x+60,base)],fill=(255,200,80,220),width=3)
        return out
    if name=="red-eye-zoom":
        e=ease(u,"inOutCubic"); s=1+2.8*e; cx,cy=398,356
        cw,ch=int(W/s),int(H/s)
        x0=min(max(0,cx-cw//2),W-cw); y0=min(max(0,cy-ch//2),H-ch)
        crop=src.crop((x0,y0,x0+cw,y0+ch)).resize((W,H),Image.LANCZOS)
        return Image.blend(crop,dst,min(1,max(0,(u-.7)/.3)))
    if name=="lava-water-fin-wipe":
        e=ease(u,"inOutSine"); x=int(e*(W+180))-90
        out=src.copy()
        if x>0: out.paste(dst.crop((0,0,min(x,W),H)),(0,0))
        d=ImageDraw.Draw(out,"RGBA")
        d.rectangle([x-16,0,x+16,H],fill=(255,115,28,205))
        d.rectangle([x-5,0,x+5,H],fill=(255,205,110,230))
        d.polygon([(x,720),(x+78,600),(x+88,730)],fill=(64,104,138,255))   # pinna megalodonte
        d.polygon([(x+40,665),(x+78,600),(x+88,730)],fill=(42,74,104,255))
        for i in range(16):
            yv=(i*67+int(u*300))%H; d.ellipse([x-9,yv,x+9,yv+18],fill=(255,190,80,185))
        return out
    if name=="ember-dissolve":
        out=Image.blend(src,dst,u); d=ImageDraw.Draw(out,"RGBA")
        n=int(110*4*u*(1-u))
        for i in range(n):
            x=(i*97+int(u*180))%W; y=H-((i*61+int(u*760))%H); r=2+(i%4)
            d.ellipse([x-r*2,y-r*2,x+r*2,y+r*2],fill=(255,120,30,70))
            d.ellipse([x-r,y-r,x+r,y+r],fill=(255,185,70,225))
        return out
    # gate-transition con shading pietra
    gw=int(W*0.38*math.sin(math.pi*u))  # gate mai vuoto: fessura centrale con arena visibile
    out=dst.copy() if u>=.5 else src.copy(); d=ImageDraw.Draw(out,"RGBA")
    for side in (0,1):
        x0=0 if side==0 else W-gw
        d.rectangle([x0,0,x0+gw,H],fill=(74,60,70,255))
        d.rectangle([x0,0,x0+gw//3,H],fill=(92,76,86,255))
        for yv in range(0,H,110): d.line([x0,yv,x0+gw,yv],fill=(42,34,44,255),width=6)
        for xv in range(0,gw,90): d.line([x0+xv,0,x0+xv,H],fill=(52,42,54,160),width=4)
    d.rectangle([gw-5,0,gw+5,H],fill=(255,175,60,255))
    d.rectangle([W-gw-5,0,W-gw+5,H],fill=(255,175,60,255))
    return out

proc=subprocess.Popen(["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
    "-r",str(FPS),"-i","-","-an","-c:v","libx264","-threads","1","-preset","veryfast",
    "-pix_fmt","yuv420p","-crf","20","-movflags","+faststart",OUT],
    stdin=subprocess.PIPE,stderr=subprocess.DEVNULL)
prev=None; diffs=[]; lums=[]; thumbs=[]
for si,(name,sf,st,df,dt,anchor,color) in enumerate(SEGS):
    srcs,dsts=load_clip(sf,st),load_clip(df,dt)
    for f in range(SEG):
        t=f/SEG; u=min(1,max(0,(t-0.25)/0.5))
        im=trans(name,Image.fromarray(srcs[f]),Image.fromarray(dsts[f]),u)
        spill=math.sin(math.pi*u) if 0<u<1 else 0.25
        im=grade(im,anchor,color,spill)
        d=ImageDraw.Draw(im,"RGBA")  # braci idle: niente frame congelati negli hold
        g=si*SEG+f
        for i in range(24):
            x=(i*83+g*2)%W; y=H-((i*47+g*5)%H); r=1+(i%3)
            d.ellipse([x-r,y-r,x+r,y+r],fill=(255,175,80,140))
        arr=np.asarray(im,dtype=np.float32); lums.append(float(arr.mean()))
        if prev is not None: diffs.append(float(np.abs(arr-prev).mean()))
        prev=arr
        if f in (4,15,26): thumbs.append(im.resize((180,320)))
        if si==0 and f==4: im.save(os.path.join(BASE,"aion-vfx09-transitions-reali-frame-gate.png"))
        proc.stdin.write(im.tobytes())
proc.stdin.close(); proc.wait()
sheet=Image.new("RGB",(180*6,320*3),(10,10,14))
for i,th in enumerate(thumbs): sheet.paste(th,((i//3)*180,(i%3)*320))
sheet.save(os.path.join(BASE,"aion-vfx09-transitions-reali-contact.png"))
jumps=[i for i in range(1,len(lums)) if abs(lums[i]-lums[i-1])>25]
per_sec=[sum(1 for j in jumps if s*FPS<=j<(s+1)*FPS) for s in range(6)]
qa={"id":"vfx09-ciclo2-reali","proof":os.path.basename(OUT),"native":[W,H],"fps":FPS,
 "duration_s":6,"frames":180,"encode_threads":1,
 "transitions":[s[0] for s in SEGS],
 "plates_reali":[f"{s[1]}@{s[2]}s -> {s[3]}@{s[4]}s" for s in SEGS],
 "migliorie":["plate reali in movimento (non silhouette PIL)","grade contrasto+saturazione",
   "vignettatura","bloom leggero","light-spill oro/rosso agli ancore","denti/cancello/pinna con shading"],
 "motion_mean_abs_diff":round(float(np.mean(diffs)),3),
 "motion_peak":round(float(np.max(diffs)),3),
 "frozen_frames_pct":round(100*float(np.mean([d<0.05 for d in diffs])),2),
 "luminance_jump_frames_gt25":len(jumps),"jumps_per_second":per_sec,
 "flash_max_per_s":max(per_sec),"no_in_scene_text":True,"zero_spend":True,"upscale":False,
 "vfx07_integro":"ffprobe ok 540x960 24fps 6.0s 144 frame h264 1663512 byte",
 "correzioni_audit_agente2":["rimosse plate vfx05/vfx06 top-down con astronauta e arena duplicata: solo q07 Aion vs rivale",
   "scala rivale/Aion corretta 1.27->1.62 (target 1.615) con rescale ancorato al suolo",
   "gate mai vuoto: chiusura max 76%, fessura centrale con arena/personaggi visibili"],
 "errore_trovato":"aion-vfx04-seismic-lava-boulder.mp4 rotto: 48 byte, moov atom not found (escluso, usato q07 slam)",
 "gap":"Plate 2.5D reali ma pupazzi vettoriali: niente materiali PBR/volumi/fur/DOF film-3D; grade+bloom+spill migliorano luce, non creano 3D. Transizioni pronte da riapplicare su render Godot/Blender."}
json.dump(qa,open(os.path.join(BASE,"aion-vfx09-transitions-reali-qa.json"),"w"),indent=1,ensure_ascii=False)
print(json.dumps(qa,ensure_ascii=False))
