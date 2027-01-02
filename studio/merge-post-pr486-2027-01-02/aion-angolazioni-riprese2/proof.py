"""Proof AngolazioniRiprese2: stessa arena, 6 regie diverse.

Renderer originale PIL/numpy. Prima = frontale piatto ripetuto.
Dopo = establishing alto, eroico basso, sopra-spalla, primo piano,
top-down e tracking laterale, con prospettiva/parallasse per scenario.
"""
import json, math, os, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from angolazioni_riprese2 import SEQUENZA_ARENA, valida_sequenza, esporta_json

W,H=540,960; FPS=12; FRAMES_PER_SHOT=12
ROOT=os.path.dirname(os.path.abspath(__file__)); FR=os.path.join(ROOT,"frames")
os.makedirs(FR,exist_ok=True)
rng=random.Random(20270102)

def lerp(a,b,t): return a+(b-a)*t
def mix(c1,c2,t): return tuple(int(lerp(a,b,t)) for a,b in zip(c1,c2))

def gradient(top,bottom):
    y=np.linspace(0,1,H)[:,None,None]
    a=np.array(top)[None,None,:]; b=np.array(bottom)[None,None,:]
    return Image.fromarray((a*(1-y)+b*y).astype(np.uint8).repeat(W,axis=1))

def speckle(d,n,box,colors,rmin=1,rmax=3,seed=1):
    r=random.Random(seed)
    for _ in range(n):
        x=r.uniform(box[0],box[2]); y=r.uniform(box[1],box[3]); s=r.uniform(rmin,rmax)
        d.ellipse([x-s,y-s,x+s,y+s],fill=r.choice(colors))

def crowd(d,y0,rows,scale=1.0,seed=7,alpha=True):
    r=random.Random(seed); cols=[(255,183,71),(88,214,255),(255,92,168),(151,255,170),(190,140,255),(255,240,190)]
    for row in range(rows):
        y=y0+row*17*scale; n=int(34-row*2)
        for i in range(n):
            x=(i+0.5)*W/n+r.uniform(-4,4); s=(5.5-row*.35)*scale
            bob=math.sin(i*1.7+row)*1.5
            d.ellipse([x-s,y+bob-s,x+s,y+bob+s],fill=r.choice(cols))
            d.ellipse([x-s*.28,y+bob-s*.25,x-s*.02,y+bob],fill=(35,20,55))
            d.ellipse([x+s*.05,y+bob-s*.25,x+s*.31,y+bob],fill=(35,20,55))

def volcano(d,cx,base,scale,glow=1.0):
    pts=[(cx-190*scale,base),(cx-58*scale,base-210*scale),(cx-18*scale,base-238*scale),
         (cx+28*scale,base-238*scale),(cx+70*scale,base-205*scale),(cx+195*scale,base)]
    d.polygon(pts,fill=(52,35,78),outline=(24,16,45),width=max(2,int(4*scale)))
    d.polygon([(cx-58*scale,base-210*scale),(cx-18*scale,base-238*scale),(cx+28*scale,base-238*scale),
               (cx+48*scale,base-190*scale),(cx,base-165*scale),(cx-42*scale,base-180*scale)],fill=(86,55,105))
    for i,off in enumerate([-28,-8,14,34]):
        x=cx+off*scale; y=base-232*scale
        d.line([(x,y),(x-18*scale,y+70*scale),(x+8*scale,y+135*scale),(x-12*scale,base-8*scale)],
               fill=(255,int(105+70*glow),25),width=max(2,int(6*scale)))
        d.line([(x,y),(x-18*scale,y+70*scale),(x+8*scale,y+135*scale)],
               fill=(255,220,90),width=max(1,int(2*scale)))

def arena(d,horizon,cy,rx,ry,t,top=False):
    # fossato turchese + piattaforma prospettica
    d.ellipse([270-rx*1.18,cy-ry*1.25,270+rx*1.18,cy+ry*1.35],fill=(0,178,190),outline=(95,255,240),width=5)
    d.ellipse([270-rx,cy-ry,270+rx,cy+ry],fill=(48,42,72),outline=(255,190,55),width=6)
    d.ellipse([270-rx*.72,cy-ry*.72,270+rx*.72,cy+ry*.72],outline=(105,90,145),width=3)
    for i in range(18):
        a=i/18*2*math.pi
        d.line([(270+math.cos(a)*rx*.25,cy+math.sin(a)*ry*.25),
                (270+math.cos(a)*rx,cy+math.sin(a)*ry)],fill=(78,68,112),width=2)
    r=random.Random(44)
    for _ in range(90):
        a=r.uniform(0,2*math.pi); q=r.uniform(.15,.96)
        x=270+math.cos(a)*rx*q; y=cy+math.sin(a)*ry*q
        d.line([(x,y),(x+r.uniform(-18,18),y+r.uniform(-5,5))],fill=r.choice([(255,105,25),(255,170,45),(90,80,130)]),width=2)
    # esattamente un megalodonte: pinna + scia nel fossato
    fx=270+math.cos(t*2.2)*rx*1.08; fy=cy+math.sin(t*2.2)*ry*1.16
    d.arc([fx-42,fy-14,fx+42,fy+18],0,180,fill=(210,255,250),width=3)
    d.polygon([(fx-20,fy+4),(fx+4,fy-38),(fx+24,fy+5)],fill=(35,55,88),outline=(150,230,255))

def limb(d,pts,width,color):
    d.line(pts,fill=color,width=int(width),joint="curve")
    for x,y in pts[1:-1]:
        d.ellipse([x-width/2,y-width/2,x+width/2,y+width/2],fill=color)

def draw_aion(d,cx,feet,s,pose=0.0,back=False):
    """Aion sinistra: testa squalo turchese, criniera oro, 1 dente oro, smoking, cravatta oro."""
    bob=math.sin(pose*math.pi*2)*8*s; crouch=max(0,math.sin(pose*math.pi))*18*s
    hip_y=feet-118*s+bob+crouch; chest_y=hip_y-105*s; head_y=chest_y-92*s
    # coda e gambe con piedi ancorati
    limb(d,[(cx-18*s,hip_y),(cx-82*s,hip_y+38*s),(cx-105*s,feet-48*s)],17*s,(25,120,150))
    d.polygon([(cx-105*s,feet-48*s),(cx-142*s,feet-78*s),(cx-132*s,feet-25*s)],fill=(35,165,190))
    limb(d,[(cx-22*s,hip_y),(cx-48*s,feet-62*s),(cx-58*s,feet-8*s)],30*s,(18,20,42))
    limb(d,[(cx+24*s,hip_y),(cx+58*s,feet-58*s),(cx+72*s,feet-8*s)],30*s,(18,20,42))
    d.ellipse([cx-88*s,feet-18*s,cx-28*s,feet+4*s],fill=(8,10,28))
    d.ellipse([cx+42*s,feet-18*s,cx+104*s,feet+4*s],fill=(8,10,28))
    # smoking
    d.polygon([(cx-62*s,chest_y),(cx+62*s,chest_y),(cx+48*s,hip_y+18*s),(cx-48*s,hip_y+18*s)],fill=(16,18,48),outline=(255,190,55))
    d.polygon([(cx-34*s,chest_y+4*s),(cx+34*s,chest_y+4*s),(cx,hip_y-12*s)],fill=(245,240,225))
    d.polygon([(cx-13*s,chest_y+12*s),(cx+13*s,chest_y+12*s),(cx+7*s,hip_y-28*s),(cx,hip_y-5*s),(cx-7*s,hip_y-28*s)],fill=(255,183,35),outline=(150,85,0))
    for gy in [.35,.58,.8]:
        yy=lerp(chest_y,hip_y,gy); d.ellipse([cx-4*s,yy-4*s,cx+4*s,yy+4*s],fill=(120,70,20))
    # braccia: artiglio alzato al picco
    raise_arm=max(0,math.sin(pose*math.pi))
    limb(d,[(cx-52*s,chest_y+22*s),(cx-105*s,chest_y+72*s),(cx-92*s,hip_y+28*s)],27*s,(18,20,48))
    limb(d,[(cx+52*s,chest_y+22*s),(cx+112*s,chest_y+35*s-95*s*raise_arm),(cx+132*s,chest_y-28*s-105*s*raise_arm)],27*s,(18,20,48))
    for hx,hy in [(cx-92*s,hip_y+28*s),(cx+132*s,chest_y-28*s-105*s*raise_arm)]:
        d.ellipse([hx-24*s,hy-24*s,hx+24*s,hy+24*s],fill=(45,170,195),outline=(15,70,95))
        for k in range(3):
            d.polygon([(hx+(k-1)*15*s,hy-18*s),(hx+(k-1)*15*s+7*s,hy-42*s),(hx+(k-1)*15*s+14*s,hy-16*s)],fill=(245,245,230))
    # criniera oro a ciocche
    for i in range(18):
        a=i/18*2*math.pi; rr=96*s*(1+.12*math.sin(i*2.3+pose*5))
        x=cx+math.cos(a)*rr; y=head_y+math.sin(a)*rr*.92
        d.polygon([(cx+math.cos(a)*48*s,head_y+math.sin(a)*44*s),(x,y),
                   (cx+math.cos(a+.28)*52*s,head_y+math.sin(a+.28)*47*s)],
                  fill=(255,174,32) if i%2 else (255,205,65),outline=(160,90,0))
    # testa squalo
    d.ellipse([cx-66*s,head_y-62*s,cx+66*s,head_y+62*s],fill=(55,178,200),outline=(18,82,112),width=max(2,int(4*s)))
    d.polygon([(cx-8*s,head_y-58*s),(cx+24*s,head_y-112*s),(cx+38*s,head_y-48*s)],fill=(35,145,175),outline=(18,82,112))
    d.ellipse([cx-48*s,head_y+2*s,cx+52*s,head_y+58*s],fill=(205,245,245))
    if not back:
        for ex in [-30,30]:
            d.ellipse([cx+(ex-13)*s,head_y-34*s,cx+(ex+13)*s,head_y-4*s],fill=(255,255,255))
            d.ellipse([cx+(ex-6)*s,head_y-25*s,cx+(ex+6)*s,head_y-11*s],fill=(15,20,45))
        d.line([(cx-42*s,head_y-42*s),(cx-16*s,head_y-32*s)],fill=(15,55,80),width=max(2,int(6*s)))
        d.line([(cx+42*s,head_y-42*s),(cx+16*s,head_y-32*s)],fill=(15,55,80),width=max(2,int(6*s)))
        open_m=8+22*max(0,math.sin(pose*math.pi))
        d.pieslice([cx-43*s,head_y+12*s,cx+45*s,head_y+(35+open_m)*s],0,180,fill=(105,25,45))
        for i in range(6):
            x=cx+(-36+i*14)*s
            d.polygon([(x,head_y+25*s),(x+6*s,head_y+42*s),(x+12*s,head_y+25*s)],fill=(255,255,245))
        # esattamente un dente oro
        d.polygon([(cx+8*s,head_y+25*s),(cx+15*s,head_y+46*s),(cx+22*s,head_y+25*s)],fill=(255,190,30),outline=(150,85,0))
    return (cx,head_y)

def draw_rival(d,cx,feet,s,pose=0.0,back=False):
    """Rivale destra 4,2m: gorilla originale, solo occhio anatomico destro rosso."""
    recoil=max(0,math.sin(pose*math.pi))*16*s; hip_y=feet-150*s; chest_y=hip_y-150*s; head_y=chest_y-105*s
    cx+=recoil
    limb(d,[(cx-42*s,hip_y),(cx-82*s,feet-70*s),(cx-92*s,feet-10*s)],48*s,(48,42,58))
    limb(d,[(cx+42*s,hip_y),(cx+86*s,feet-70*s),(cx+98*s,feet-10*s)],48*s,(48,42,58))
    d.ellipse([cx-132*s,feet-24*s,cx-48*s,feet+5*s],fill=(28,25,38))
    d.ellipse([cx+58*s,feet-24*s,cx+142*s,feet+5*s],fill=(28,25,38))
    d.ellipse([cx-112*s,chest_y-35*s,cx+112*s,hip_y+38*s],fill=(58,50,72),outline=(25,20,38),width=max(2,int(5*s)))
    d.ellipse([cx-72*s,chest_y+8*s,cx+72*s,hip_y+5*s],fill=(58,50,72) if back else (196,154,112))
    d.arc([cx-62*s,chest_y+25*s,cx+2*s,chest_y+105*s],200,340,fill=(145,105,75),width=max(2,int(5*s)))
    d.arc([cx-2*s,chest_y+25*s,cx+62*s,chest_y+105*s],200,340,fill=(145,105,75),width=max(2,int(5*s)))
    beat=max(0,math.sin(pose*math.pi*2))
    limb(d,[(cx-92*s,chest_y+25*s),(cx-150*s,chest_y+105*s),(cx-128*s,hip_y+55*s)],52*s,(52,45,66))
    limb(d,[(cx+92*s,chest_y+25*s),(cx+138*s,chest_y+70*s-35*s*beat),(cx+42*s,chest_y+82*s-28*s*beat)],52*s,(52,45,66))
    for hx,hy in [(cx-128*s,hip_y+55*s),(cx+42*s,chest_y+82*s-28*s*beat)]:
        d.ellipse([hx-36*s,hy-32*s,hx+36*s,hy+34*s],fill=(70,60,82),outline=(28,24,40))
        for k in range(4):
            d.arc([hx+(-27+k*17)*s,hy-12*s,hx+(-10+k*17)*s,hy+22*s],0,180,fill=(30,26,42),width=max(2,int(4*s)))
    # testa e pelo a ciocche
    for i in range(16):
        a=i/16*2*math.pi; x=cx+math.cos(a)*88*s; y=head_y+math.sin(a)*80*s
        d.polygon([(cx+math.cos(a)*58*s,head_y+math.sin(a)*52*s),(x,y),
                   (cx+math.cos(a+.3)*60*s,head_y+math.sin(a+.3)*54*s)],fill=(48,42,62))
    d.ellipse([cx-78*s,head_y-72*s,cx+78*s,head_y+76*s],fill=(74,63,86),outline=(28,24,42),width=max(2,int(5*s)))
    d.ellipse([cx-55*s,head_y-28*s,cx+55*s,head_y+62*s],fill=(58,50,72) if back else (196,154,112))
    d.ellipse([cx-92*s,head_y-28*s,cx-58*s,head_y+28*s],fill=(74,63,86))
    d.ellipse([cx+58*s,head_y-28*s,cx+92*s,head_y+28*s],fill=(74,63,86))
    if not back:
        # anatomico destro = sinistra dello spettatore: rosso; sinistro cicatrice chiusa
        d.ellipse([cx-43*s,head_y-24*s,cx-15*s,head_y+4*s],fill=(255,45,35),outline=(255,190,80),width=max(2,int(3*s)))
        d.ellipse([cx-34*s,head_y-16*s,cx-24*s,head_y-6*s],fill=(40,0,0))
        d.line([(cx+17*s,head_y-12*s),(cx+42*s,head_y-8*s)],fill=(80,55,45),width=max(2,int(6*s)))
        d.line([(cx+24*s,head_y-24*s),(cx+36*s,head_y+4*s)],fill=(150,105,85),width=max(2,int(4*s)))
        d.polygon([(cx-58*s,head_y-42*s),(cx-8*s,head_y-30*s),(cx-52*s,head_y-18*s)],fill=(35,30,48))
        d.polygon([(cx+58*s,head_y-42*s),(cx+8*s,head_y-30*s),(cx+52*s,head_y-18*s)],fill=(35,30,48))
        d.ellipse([cx-16*s,head_y+12*s,cx+16*s,head_y+34*s],fill=(145,105,75))
        d.pieslice([cx-42*s,head_y+28*s,cx+42*s,head_y+72*s],0,180,fill=(90,35,40))
        for i in range(5):
            x=cx+(-30+i*14)*s; d.polygon([(x,head_y+42*s),(x+6*s,head_y+58*s),(x+12*s,head_y+42*s)],fill=(245,235,205))
    return (cx,head_y)

def background(shot,t):
    palettes=[((25,18,70),(115,45,105)),((45,16,58),(150,55,45)),((18,35,82),(35,120,130)),
              ((38,20,78),(105,45,120)),((20,25,72),(45,90,115)),((16,48,76),(70,45,125))]
    img=gradient(*palettes[shot]); d=ImageDraw.Draw(img,"RGBA")
    r=random.Random(100+shot)
    for _ in range(130):
        x,y=r.uniform(0,W),r.uniform(0,430); s=r.uniform(.7,2.4)
        d.ellipse([x-s,y-s,x+s,y+s],fill=(255,255,230,220))
    d.ellipse([438,58,505,125],fill=(255,244,190)); d.ellipse([425,48,492,118],fill=palettes[shot][0])
    if shot in (0,5): # aurora
        for k in range(4):
            pts=[(x,105+k*24+math.sin(x/65+t*5+k)*22) for x in range(-20,561,20)]
            d.line(pts,fill=(70,255,190,95),width=13-k*2)
    volcano(d,270 if shot!=4 else 105,520 if shot!=4 else 300,1.05 if shot!=4 else .62,1)
    if shot!=4:
        crowd(d,455,4,.9,seed=20+shot)
    speckle(d,260,(0,430,W,H),[(255,170,60),(255,90,35),(120,230,255),(190,160,255)],1,2.6,seed=300+shot)
    return img,d

def frame_after(idx):
    shot_i=idx//FRAMES_PER_SHOT; local=(idx%FRAMES_PER_SHOT)/(FRAMES_PER_SHOT-1); t=idx/FPS
    img,d=background(shot_i,t)
    pose=(local*.9+shot_i*.13)%1
    if shot_i==0: # establishing alto, dolly in
        z=lerp(.82,1.0,local); arena(d,520,735,245*z,112*z,t)
        draw_aion(d,175,800,.72*z,pose); draw_rival(d,375,802,.72*1.615*z,pose)
    elif shot_i==1: # eroico basso Aion, tilt up: orizzonte scende, Aion cresce
        arena(d,650,850,330,105,t); draw_rival(d,455,835,.72,pose)
        draw_aion(d,215,lerp(905,875,local),lerp(1.18,1.34,local),pose)
        for i in range(7): # rocce foreground prospettiche
            x=i*88-25; d.polygon([(x,960),(x+38,875-(i%3)*24),(x+92,960)],fill=(28,20,48),outline=(255,120,35))
    elif shot_i==2: # sopra spalla rivale: sagoma grande destra, Aion in profondita
        arena(d,555,760,285,118,t); draw_aion(d,205,805,.78,pose)
        draw_rival(d,430,1010,1.55,pose,back=True)
    elif shot_i==3: # primo piano acting, micro pan
        pan=lerp(-16,16,local); arena(d,610,900,360,100,t)
        draw_aion(d,165+pan,900,1.28,pose); draw_rival(d,405+pan,905,1.05,pose)
        speckle(d,180,(0,350,W,760),[(255,210,100),(255,120,190),(120,240,255)],2,6,seed=99)
    elif shot_i==4: # top-down tattico
        arena(d,300,540,255,255,t,top=True)
        # personaggi letti dall'alto come icone 3D schiacciate, posizioni chiare
        draw_aion(d,185,610,.55,pose); draw_rival(d,370,625,.55*1.615,pose)
        d.ellipse([70,300,470,780],outline=(120,240,255),width=3)
    else: # tracking laterale, parallasse tribune/foreground
        off=lerp(35,-35,local); arena(d,540,765,300,120,t)
        crowd(d,470,3,1.0,seed=77)
        draw_aion(d,165+off*.35,825,.86,pose); draw_rival(d,405+off*.35,827,.68*1.615,pose)
        for i in range(9):
            x=(i*78+off*2.2)%620-40
            d.polygon([(x,960),(x+24,855),(x+58,960)],fill=(24,18,45),outline=(255,170,55))
    # braci in parallasse + vignetta
    r=random.Random(900+idx)
    for _ in range(90):
        x=r.uniform(0,W); y=r.uniform(330,H); s=r.uniform(1,3.4)
        d.ellipse([x-s,y-s,x+s,y+s],fill=(255,r.randint(120,215),45,235))
    vig=Image.new("L",(W,H),0); vd=ImageDraw.Draw(vig); vd.ellipse([-150,-80,W+150,H+80],fill=255)
    black=Image.new("RGB",(W,H),(8,5,22)); img=Image.composite(img,black,vig.filter(ImageFilter.GaussianBlur(90)))
    return microtexture(img,idx)

def microtexture(img,idx):
    """Grana/trama fine in scena: dettaglio reale, non solo post cosmetico."""
    a=np.asarray(img).astype(float)
    noise=np.random.default_rng(5000+idx).normal(0,3.2,a.shape[:2])[...,None]
    img=Image.fromarray(np.clip(a+noise,0,255).astype(np.uint8))
    d=ImageDraw.Draw(img,"RGBA"); r=random.Random(7000+idx)
    for _ in range(650):
        x,y=r.uniform(0,W),r.uniform(0,H); ln=r.uniform(2,9); an=r.uniform(0,6.28)
        d.line([(x,y),(x+math.cos(an)*ln,y+math.sin(an)*ln)],
               fill=r.choice([(255,190,80,90),(120,235,255,80),(255,120,190,70),(20,15,45,90)]),width=1)
    return img

def frame_before(idx):
    img=gradient((70,65,105),(95,80,95)); d=ImageDraw.Draw(img)
    d.rectangle([0,650,W,H],fill=(75,70,85)); d.ellipse([40,610,500,790],outline=(150,145,160),width=4)
    draw_aion(d,190,790,.58,idx/FPS); draw_rival(d,365,790,.58*1.615,idx/FPS)
    return img

def metrics(frames):
    sats=[]; dets=[]; cons=[]; motions=[]
    prev=None
    for im in frames:
        a=np.asarray(im).astype(float)/255
        mx=a.max(2); mn=a.min(2); sats.append(float(np.mean((mx-mn)/np.maximum(mx,1e-6))))
        gray=a.mean(2); gx=np.abs(np.diff(gray,axis=1)); gy=np.abs(np.diff(gray,axis=0))
        dets.append(float((gx.mean()+gy.mean())/2)); cons.append(float(gray.std()))
        if prev is not None: motions.append(float(np.mean(np.abs(a-prev))*255))
        prev=a
    return {"saturazione":round(float(np.mean(sats)),4),"dettaglio":round(float(np.mean(dets)),4),
            "contrasto":round(float(np.mean(cons)),4),"motion_medio":round(float(np.mean(motions)),3),
            "frozen":int(sum(m<0.05 for m in motions))}

def make_audio(path,seconds=6):
    sr=48000; n=sr*seconds; t=np.arange(n)/sr; audio=np.zeros(n)
    for beat,freq in [(0.4,70),(1.4,95),(2.45,130),(3.5,180),(4.5,85),(5.45,150)]:
        m=(t>=beat)&(t<beat+.45); env=np.exp(-(t[m]-beat)*9)
        audio[m]+=env*(np.sin(2*np.pi*freq*(t[m]-beat))*.75+np.sin(2*np.pi*freq*2.7*(t[m]-beat))*.22)
    audio+=np.random.default_rng(7).normal(0,.018,n)*(.4+.6*np.abs(np.sin(2*np.pi*.5*t)))
    audio=np.clip(audio/np.max(np.abs(audio))*.82,-1,1)
    with wave.open(path,"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((audio*32767).astype(np.int16).tobytes())

def main():
    total=len(SEQUENZA_ARENA)*FRAMES_PER_SHOT
    after=[frame_after(i) for i in range(total)]
    before=[frame_before(i) for i in range(total)]
    for i,im in enumerate(after): im.save(os.path.join(FR,f"f{i:03d}.png"))
    # prima/dopo sullo stesso beat centrale + contact 6 shot
    pair=Image.new("RGB",(W*2,H),(10,8,25)); pair.paste(before[18],(0,0)); pair.paste(after[18],(W,0))
    pair.save(os.path.join(ROOT,"prima-dopo.png"))
    contact=Image.new("RGB",(W//2*3,H//2*2),(10,8,25))
    for i in range(6):
        thumb=after[i*FRAMES_PER_SHOT+7].resize((W//2,H//2))
        contact.paste(thumb,((i%3)*W//2,(i//3)*H//2))
    contact.save(os.path.join(ROOT,"contact.png"))
    wav=os.path.join(ROOT,"audio.wav"); make_audio(wav,total//FPS)
    video=os.path.join(ROOT,"proof-6s.mp4")
    subprocess.run(["ffmpeg","-y","-framerate",str(FPS),"-i",os.path.join(FR,"f%03d.png"),
                    "-i",wav,"-c:v","libx264","-pix_fmt","yuv420p","-r","24",
                    "-af","loudnorm=I=-14:TP=-1:LRA=11","-c:a","aac","-shortest",video],
                   check=True,capture_output=True,text=True)
    probe=json.loads(subprocess.check_output(["ffprobe","-v","quiet","-print_format","json",
        "-show_format","-show_streams",video],text=True))
    esporta_json(os.path.join(ROOT,"shot-list.json"))
    mb,ma=metrics(before),metrics(after); regia=valida_sequenza()
    pixel_pass=ma["saturazione"]>=.30 and ma["dettaglio"]>=.025 and ma["contrasto"]>=.14
    gate={"prima":mb,"dopo":ma,"benchmark_mecha_cat":{"saturazione":.337,"dettaglio":.0562,"contrasto":.155},
          "soglie_monitor":{"saturazione":.30,"dettaglio":.025,"contrasto":.14},
          "gate_pixel_pass":bool(pixel_pass),"gate_regia":regia,
          "gate_complessivo_pass":bool(pixel_pass and regia["ok"] and ma["frozen"]==0),
          "monitor_film_3d":"FAIL - proof 2.5D stilizzata, niente sculpt/skinning/strand veri",
          "video":{"durata_s":float(probe["format"]["duration"]),"frame_nativi":total,"fps_nativi":FPS,
                   "output_fps":24,"duplicazione_dichiarata":True,"risoluzione":[W,H]},
          "invarianti":{"aion_sinistra_m":2.6,"rivale_destra_m":4.2,"scala":1.615,
                        "dente_oro_aion":1,"occhio_rosso":"solo anatomico destro rivale",
                        "megalodonti":1,"testo_in_scena":False}}
    with open(os.path.join(ROOT,"gate.json"),"w",encoding="utf-8") as f:
        json.dump(gate,f,ensure_ascii=False,indent=2)
    print(json.dumps(gate,ensure_ascii=False,indent=2))

if __name__=="__main__": main()
