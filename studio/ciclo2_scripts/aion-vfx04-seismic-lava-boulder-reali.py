#!/usr/bin/env python3
"""AION vfx04 rigenerato su plate REALI q07 (il vecchio mp4 era 48 byte, moov assente).
540x960 30fps 6s: carica occhio rosso -> slam sismico (crepe/shockwave/polvere/shake)
-> super forza solleva masso lava -> proiettile/clash + 1 pinna megalodonte nel fossato.
Aion sinistra, rivale destra, scala 1.615 via scale_fix vfx09, niente testo, flash<=3/s.
Registra anche le 6 transizioni vfx09 nel catalogo effetti con ancore/easing (idempotente).
CPU leggera, encode 1 thread, zero spend."""
import math, subprocess, json, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W,H,FPS,SEG=540,960,30,60
BASE=os.path.dirname(os.path.abspath(__file__))
OUT=os.path.join(BASE,"aion-vfx04-seismic-lava-boulder.mp4")
ACTS=[0.2,5.0,6.0]  # q07: carica+slam / super forza masso / proiettile+clash

def scale_fix(im):
    """Scala rivale/Aion 1.27 -> 1.615 (target), ancorata al suolo y=815 (da vfx09)."""
    def scaled(cx,cy,k):
        return im.transform((W,H),Image.AFFINE,(1/k,0,cx-cx/k,0,1/k,cy-cy/k),resample=Image.BILINEAR)
    left,right=scaled(150,815,0.88),scaled(420,815,1.12)
    gx=np.arange(W,dtype=np.float32); gy=np.arange(H,dtype=np.float32)
    ml=(np.clip((300-gx)/90,0,1)[None,:]*np.clip((gy-300)/120,0,1)[:,None]*255).astype(np.uint8)
    mr=(np.clip((gx-250)/90,0,1)[None,:]*np.clip((gy-110)/120,0,1)[:,None]*255).astype(np.uint8)
    out=im.copy(); out.paste(left,(0,0),Image.fromarray(ml)); out.paste(right,(0,0),Image.fromarray(mr))
    return out

def load_clip(t0):
    cmd=["ffmpeg","-v","error","-ss",str(t0),"-i",os.path.join(BASE,"aion-q07-poteri-vfx-8s.mp4"),
         "-frames:v",str(SEG),"-vf",f"fps={FPS},scale={W}:{H}","-f","rawvideo","-pix_fmt","rgb24","-"]
    raw=subprocess.check_output(cmd); n=len(raw)//(W*H*3)
    arr=np.frombuffer(raw[:n*W*H*3],dtype=np.uint8).reshape(n,H,W,3)
    if n<SEG: arr=np.concatenate([arr,np.repeat(arr[-1:],SEG-n,axis=0)])
    return [scale_fix(Image.fromarray(f)) for f in arr]

yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
dist=np.sqrt(((xx-W/2)/(W*0.72))**2+((yy-H/2)/(H*0.62))**2)
VIG=np.clip(1-0.32*np.clip(dist-0.55,0,1)**1.5,0.62,1)[...,None].astype(np.float32)
def grade(im):
    a=np.asarray(im,dtype=np.float32); a=(a-128)*1.07+128
    g=a.mean(axis=2,keepdims=True); a=np.clip((g+(a-g)*1.12)*VIG,0,255).astype(np.uint8)
    im=Image.fromarray(a)
    bloom=im.resize((W//4,H//4)).filter(ImageFilter.GaussianBlur(6)).resize((W,H))
    return Image.blend(im,Image.blend(im,bloom,0.5),0.16)

rng=random.Random(404)
CRACKS=[]
for i in range(9):  # crepe radiali deterministiche dall'ancora slam
    ang=math.radians(-165+i*22+rng.uniform(-6,6)); pts=[(330,768)]; x,y=330,768
    for s in range(5):
        step=rng.uniform(38,72); a=ang+rng.uniform(-0.28,0.28)
        x+=math.cos(a)*step; y+=abs(math.sin(a))*step*0.42; pts.append((x,y))
    CRACKS.append(pts)
DEBRIS=[(rng.uniform(-1,1),rng.uniform(0.6,1.6),rng.uniform(2,6)) for _ in range(42)]

def overlay(im,g):
    """g = frame globale 0..179. Impatti: slam g=32, proiettile g=131, clash g=160."""
    d=ImageDraw.Draw(im,"RGBA"); t=g/FPS
    # crepe lava + shockwave dopo lo slam (atto 1) e riaccese al clash (atto 3)
    for start,anchor in ((32,(330,768)),(160,(270,790))):
        age=(g-start)/FPS
        if 0<=age<1.9:
            fade=max(0.0,1-age/1.9); grow=min(1,age/0.45)
            for pts in CRACKS:
                n=max(2,int(len(pts)*grow)); p=[(anchor[0]+(x-330),anchor[1]+(y-768)) for x,y in pts[:n]]
                d.line(p,fill=(255,90,25,int(200*fade)),width=7)
                d.line(p,fill=(255,205,110,int(235*fade)),width=3)
            r=40+age*330
            d.ellipse([anchor[0]-r,anchor[1]-r*0.30,anchor[0]+r,anchor[1]+r*0.30],
                      outline=(255,170,70,int(190*max(0,1-age/1.1))),width=6)
            for vx,vy,rad in DEBRIS:  # detriti balistici + polvere
                px=anchor[0]+vx*190*age; py=anchor[1]-vy*150*age+190*age*age
                if py<anchor[1]+26:
                    d.ellipse([px-rad,py-rad,px+rad,py+rad],fill=(255,150,60,int(220*fade)))
    # braci sul masso lava sollevato (atto 2, sopra Aion a sinistra)
    if 60<=g<120:
        u=(g-60)/60
        for i in range(26):
            x=105+((i*53+g*3)%150)-30; y=430-((i*37+g*6)%240); r=1+(i%3)
            d.ellipse([x-r*2,y-r*2,x+r*2,y+r*2],fill=(255,120,30,80))
            d.ellipse([x-r,y-r,x+r,y+r],fill=(255,190,80,225))
        d.ellipse([60,760,210,800],outline=(255,180,60,int(120+80*math.sin(u*math.pi))),width=4)
    # atto 3: pozze lava + esattamente 1 pinna megalodonte nel fossato in primo piano
    if g>=120:
        u=(g-120)/60
        for cx,cy,rx in ((150,838,86),(390,852,104)):
            d.ellipse([cx-rx,cy-14,cx+rx,cy+14],fill=(255,95,25,120))
            d.ellipse([cx-rx*0.6,cy-8,cx+rx*0.6,cy+8],fill=(255,185,80,150))
        fx=70+u*400; fy=886+math.sin(u*math.pi*2)*5
        d.ellipse([fx-95,fy+16,fx+95,fy+34],outline=(90,140,175,170),width=4)  # scia
        d.polygon([(fx-52,fy+26),(fx+6,fy-58),(fx+58,fy+26)],fill=(52,86,116,255))
        d.polygon([(fx+6,fy-58),(fx+58,fy+26),(fx+14,fy+26)],fill=(36,62,88,255))
    # braci idle: niente frame congelati
    for i in range(22):
        x=(i*83+g*2)%W; y=H-((i*47+g*5)%H); r=1+(i%3)
        d.ellipse([x-r,y-r,x+r,y+r],fill=(255,175,80,130))
    return im

def shake_offset(g):
    for start,amp in ((32,9),(131,6),(160,8)):
        age=g-start
        if 0<=age<14:
            k=amp*(1-age/14); return int(k*math.sin(age*2.4)),int(k*0.6*math.cos(age*3.1))
    return 0,0

clips=[load_clip(t) for t in ACTS]
proc=subprocess.Popen(["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
    "-r",str(FPS),"-i","-","-an","-c:v","libx264","-threads","1","-preset","veryfast",
    "-pix_fmt","yuv420p","-crf","20","-movflags","+faststart",OUT],
    stdin=subprocess.PIPE,stderr=subprocess.DEVNULL)
prev=None; diffs=[]; lums=[]; thumbs=[]
for g in range(180):
    act,f=g//SEG,g%SEG; im=clips[act][f].copy()
    if f>=SEG-9 and act<2:  # dissolve braci tra atti, 0.3s
        im=Image.blend(im,clips[act+1][f-(SEG-9)],(f-(SEG-9)+1)/10)
    im=overlay(im,g); im=grade(im)
    dx,dy=shake_offset(g)
    if dx or dy:
        bg=im.resize((W+24,H+24)); im=bg.crop((12+dx,12+dy,12+dx+W,12+dy+H))
    arr=np.asarray(im,dtype=np.float32); lums.append(float(arr.mean()))
    if prev is not None: diffs.append(float(np.abs(arr-prev).mean()))
    prev=arr
    if g in (15,40,80,110,140,170): thumbs.append(im.resize((270,480)))
    proc.stdin.write(im.tobytes())
proc.stdin.close(); proc.wait()
sheet=Image.new("RGB",(270*3,480*2),(10,10,14))
for i,th in enumerate(thumbs): sheet.paste(th,((i%3)*270,(i//3)*480))
sheet.save(os.path.join(BASE,"aion-vfx04-seismic-lava-boulder-contact.png"))
jumps=[i for i in range(1,len(lums)) if abs(lums[i]-lums[i-1])>25]
per_sec=[sum(1 for j in jumps if s*FPS<=j<(s+1)*FPS) for s in range(6)]
qa={"id":"vfx04-seismic-lava-boulder-reali","proof":os.path.basename(OUT),
 "rigenerato":"vecchio mp4 rotto 48 byte moov assente -> plate reali q07",
 "native":[W,H],"fps":FPS,"duration_s":6,"frames":180,"encode_threads":1,"upscale":False,
 "plates_reali":[f"aion-q07-poteri-vfx-8s.mp4@{t}s..{t+2}s" for t in ACTS],
 "beats":["carica occhio rosso rivale","slam sismico crepe/shockwave/detriti/shake",
          "super forza solleva masso lava","proiettile a segno","clash oro/rosso","1 pinna megalodonte fossato"],
 "cast":{"aion_left":1,"rival_right":1,"scale_rival_aion":1.615,"megalodon_fin":1},
 "motion_mean_abs_diff":round(float(np.mean(diffs)),3),"motion_peak":round(float(np.max(diffs)),3),
 "frozen_frames_pct":round(100*float(np.mean([d<0.05 for d in diffs])),2),
 "luminance_jump_frames_gt25":len(jumps),"jumps_per_second":per_sec,
 "flash_max_per_s":max(per_sec),"no_in_scene_text":True,"zero_spend":True,
 "gap":"Plate 2.5D reali ma pupazzi vettoriali: overlay sismici grafici, niente sim volumi/PBR/fur film-3D. Pronto da riapplicare su render Godot/Blender."}
json.dump(qa,open(os.path.join(BASE,"aion-vfx04-seismic-lava-boulder-qa.json"),"w"),indent=1,ensure_ascii=False)

# --- Registrazione 6 transizioni vfx09 nel catalogo (ancore/easing, idempotente) ---
cat_path=os.path.join(BASE,"aion-motion-effects-transitions-catalog.json")
cat=json.load(open(cat_path))
VFX09=[
 ("golden-roar-iris","iris dorato dal ruggito Aion",(163,555),"inOutCubic","raggio 0->900px, anelli oro concentrici"),
 ("bite-chomp-cut","cut mascella: denti sopra/sotto chiudono e riaprono",(270,520),"linear-gap+blend0.4-0.6","gap H*0.5*|1-2u|, denti con shading"),
 ("red-eye-zoom","zoom in sull'occhio rosso rivale poi dissolve",(398,356),"inOutCubic","scala 1->3.8x ancorata occhio, blend da u=0.7"),
 ("lava-water-fin-wipe","wipe lava/acqua con pinna megalodonte unica",(270,700),"inOutSine","bordo x -90->W+90, pinna con shading, braci"),
 ("ember-dissolve","dissolve con braci ascendenti",(270,520),"linear","110 braci max a meta transizione"),
 ("gate-transition","cancelli arena pietra, mai vuoti (fessura centrale)",(270,520),"sin(pi*u)","chiusura max 76%, bordi oro, shading pietra"),
]
by_id={t["id"]:t for t in cat["transitions"]}
for tid,desc,(ax,ay),easing,note in VFX09:
    entry=by_id.get(tid)
    if entry is None:
        entry={"id":tid,"kind":"transition","owner":"Arena","duration_s":0.5,"fps":30,"frames":15,
               "layers":["characters","effects"],"audio_cue":"whoosh","camera":"static-readable",
               "qa":{"no_text_in_scene":True,"flash_per_s_max":3,"identity_locked":True,"one_megalodon_only":True},
               "export":["Blender","Godot","glTF","Lottie","xsheet-csv"]}
        cat["transitions"].append(entry); by_id[tid]=entry
    entry.update({"description_it":desc,"easing":easing,
        "anchor_px_540x960":[ax,ay],"anchor_norm":[round(ax/W,3),round(ay/H,3)],
        "vfx09_note":note,"proof":"aion-vfx09-transitions-reali-6s.mp4",
        "scale_rival_aion":1.615})
cat["version"]="1.1"
cat["qa"].update({"effects":len(cat["effects"]),"movements":len(cat["movements"]),
  "transitions":len(cat["transitions"]),"combos":len(cat["combos_1v1"]),
  "total_recipes":len(cat["effects"])+len(cat["movements"])+len(cat["transitions"])+len(cat["combos_1v1"]),
  "unique_ids":len({x["id"] for k in ("effects","movements","transitions","combos_1v1") for x in cat[k]})
               ==len(cat["effects"])+len(cat["movements"])+len(cat["transitions"])+len(cat["combos_1v1"]),
  "vfx09_registered":[v[0] for v in VFX09]})
json.dump(cat,open(cat_path,"w"),indent=1,ensure_ascii=False)
qa["catalogo"]={"file":os.path.basename(cat_path),"version":cat["version"],
  "transitions_total":len(cat["transitions"]),"vfx09_registered":[v[0] for v in VFX09]}
json.dump(qa,open(os.path.join(BASE,"aion-vfx04-seismic-lava-boulder-qa.json"),"w"),indent=1,ensure_ascii=False)
print(json.dumps(qa,ensure_ascii=False))
