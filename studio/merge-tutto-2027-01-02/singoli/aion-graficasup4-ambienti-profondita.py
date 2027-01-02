#!/usr/bin/env python3
"""GraficaSup4 - Ambienti profondita superiore AION arena vulcano.
Proof procedurale originale: 7 strati con parallasse 1/Z, prospettiva atmosferica,
DOF (blur lontano/vicino), occlusione foreground, scala prospettica tribune,
riflessi fossato, 1 megalodonte. Prima = stessa composizione piatta senza cue.
Zero spend, CPU leggera.
"""
import json, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W,H=540,960
OUT=os.path.expanduser("~/workspace/your_files")
rng=np.random.default_rng(20270102)

def lerp(a,b,t): return tuple(int(a[i]+(b[i]-a[i])*t) for i in range(3))
def grad(w,h,top,bot):
    y=np.linspace(0,1,h)[:,None,None]
    a=np.array(top)[None,None,:]; b=np.array(bot)[None,None,:]
    return Image.fromarray(np.repeat((a+(b-a)*y).astype(np.uint8),w,axis=1))

# strati: nome, Z metri, parallasse px per unita camera
LAYERS=[("cielo_luna",120),("vulcano_lontano",80),("vulcano_medio",55),
        ("tribune_pubblico",34),("fossato_megalodonte",20),
        ("piattaforma",12),("foreground_rocce",5)]

def layer_sky(depth=True):
    im=grad(W+160,H,(18,14,58),(86,38,92) if depth else (52,40,80))
    d=ImageDraw.Draw(im,'RGBA')
    for _ in range(160 if depth else 40):
        x,y=rng.integers(0,W+160),rng.integers(0,420); r=rng.integers(1,3)
        d.ellipse([x-r,y-r,x+r,y+r],fill=(255,244,200,200))
    # luna con alone
    cx,cy=520,150
    if depth:
        for r,a in [(90,28),(64,45),(46,70)]:
            d.ellipse([cx-r,cy-r,cx+r,cy+r],fill=(255,214,120,a))
    d.ellipse([cx-38,cy-38,cx+38,cy+38],fill=(255,226,150,255))
    d.ellipse([cx-14,cy-20,cx+4,cy-2],fill=(238,196,110,255))
    d.ellipse([cx+8,cy+10,cx+24,cy+26],fill=(238,196,110,255))
    return im

def volcano(cx,base,h,w,col,lava=True,depth=True):
    im=Image.new('RGBA',(W+160,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    peak=(cx,base-h)
    d.polygon([(cx-w,base),(cx-w*0.28,base-h*0.72),(cx-26,base-h),(cx+30,base-h),(cx+w*0.34,base-h*0.66),(cx+w,base)],fill=col+(255,))
    if depth:  # lato in luce / ombra = volume
        d.polygon([peak,(cx+30,base-h),(cx+w*0.34,base-h*0.66),(cx+w,base),(cx+10,base)],fill=tuple(min(255,c+26) for c in col)+(255,))
        for i in range(26):  # striature roccia
            x=cx+rng.integers(-w,w); y=base-rng.integers(0,int(h*0.8))
            d.line([x,y,x+rng.integers(-30,30),y+rng.integers(20,70)],fill=tuple(max(0,c-18) for c in col)+(160,),width=3)
    if lava:
        for sx,drift in [(-10,-46),(8,38)]:
            pts=[(cx+sx,base-h+8)]
            for k in range(1,7):
                pts.append((cx+sx+drift*k/6+rng.integers(-6,7),base-h+8+k*h*0.115))
            d.line(pts,fill=(120,40,20,255),width=13 if depth else 7)
            d.line(pts,fill=(255,110,26,255),width=8 if depth else 4)
            d.line(pts,fill=(255,205,90,255),width=3)
        d.ellipse([cx-24,base-h-6,cx+26,base-h+12],fill=(255,140,40,255))
        d.ellipse([cx-14,base-h-2,cx+16,base-h+8],fill=(255,215,110,255))
    return im

def tribune(depth=True):
    im=Image.new('RGBA',(W+160,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    # tribuna curva: file piu lontane piu piccole e desaturate (prospettiva atmosferica)
    for row in range(5):
        y=470+row*34; s=0.55+row*0.16
        fog=row/6 if depth else 0
        base=lerp((70,52,110),(44,34,78),row/5)
        d.rectangle([-20,y-8,W+180,y+26],fill=base+(255,))
        n=int(15+row*2)
        for i in range(n):
            x=10+i*(W+140)/n + (row%2)*14
            hue=[(240,120,90),(90,200,220),(250,205,80),(170,130,250),(120,230,160)][(i+row)%5]
            if depth: hue=lerp(hue,(90,80,130),0.45-fog*0.45)  # lontani piu freddi
            r=13*s
            bob=math.sin(i*1.7+row)*3 if depth else 0
            d.ellipse([x-r,y-r*1.5+bob,x+r,y+r*0.6+bob],fill=hue+(255,))       # testa
            d.ellipse([x-r*0.9,y+bob,x+r*0.9,y+r*1.6+bob],fill=lerp(hue,(30,24,60),0.35)+(255,))  # corpo
            for ex in (-0.35,0.35):
                d.ellipse([x+ex*r-2,y-r*0.9+bob,x+ex*r+2,y-r*0.9+4+bob],fill=(20,16,40,255))
            if depth and i%3==0:  # braccia alzate
                d.line([x-r,y+bob,x-r*1.7,y-r*1.4+bob],fill=hue+(255,),width=max(2,int(4*s)))
                d.line([x+r,y+bob,x+r*1.7,y-r*1.4+bob],fill=hue+(255,),width=max(2,int(4*s)))
    return im

def moat(t=0.0,depth=True):
    im=Image.new('RGBA',(W+160,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.rectangle([-20,640,W+180,760],fill=(14,120,140,255))
    if depth:
        for i in range(90):  # increspature con scala prospettica
            y=648+rng.random()*104; sc=(y-640)/120
            x=rng.random()*(W+160); ln=14+sc*70
            ph=math.sin(t*2.2+x*0.02+y*0.05)
            col=lerp((40,190,205),(150,240,235),0.5+0.5*ph)
            d.line([x,y,x+ln,y],fill=col+(150,),width=max(1,int(1+sc*3)))
        # riflesso luna
        for i in range(14):
            y=650+i*7; wdt=8+i*3
            d.line([520-wdt+math.sin(t*3+i)*6,y,520+wdt+math.sin(t*3+i)*6,y],fill=(255,214,130,120),width=3)
    # esattamente 1 megalodonte: pinna + dorso + scia
    fx=250+math.sin(t*0.7)*60
    d.polygon([(fx,706),(fx+16,662),(fx+34,706)],fill=(38,52,78,255))
    d.ellipse([fx-46,700,fx+70,724],fill=(30,44,68,220))
    if depth:
        for k in range(3):
            d.arc([fx-70-k*22,694-k*4,fx+90+k*22,730+k*5],15,165,fill=(170,245,240,140-k*35),width=3)
    return im

def platform(depth=True):
    im=Image.new('RGBA',(W+160,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    d.ellipse([-90,716,W+250,1010],fill=(46,40,58,255))
    if depth:
        # lastre radiali basalto con prospettiva
        cx,cy=350,862
        for ring in range(1,6):
            rx,ry=ring*78,ring*30
            d.ellipse([cx-rx,cy-ry,cx+rx,cy+ry],outline=(24,20,36,255),width=4)
        for a in range(0,360,24):
            x2=cx+math.cos(math.radians(a))*430; y2=cy+math.sin(math.radians(a))*165
            d.line([cx,cy,x2,y2],fill=(24,20,36,220),width=4)
        for _ in range(16):  # crepe lava sottili
            x,y=rng.integers(40,660),rng.integers(770,940)
            pts=[(x,y)]
            for k in range(4): x+=rng.integers(-40,44); y+=rng.integers(-8,14); pts.append((x,y))
            d.line(pts,fill=(255,110,26,230),width=3)
            d.line(pts,fill=(255,200,90,230),width=1)
        d.ellipse([cx-120,cy-46,cx+120,cy+46],outline=(255,190,60,255),width=6)  # anello oro
        d.ellipse([cx-120,cy-46,cx+120,cy+46],outline=(255,240,180,160),width=2)
    return im

def foreground(depth=True):
    im=Image.new('RGBA',(W+160,H),(0,0,0,0)); d=ImageDraw.Draw(im)
    for cx,cy,r in [(-10,930,120),(90,975,90),(640,940,130),(560,990,95)]:
        d.polygon([(cx-r,cy+r),(cx-r*0.5,cy-r*0.4),(cx,cy-r),(cx+r*0.6,cy-r*0.3),(cx+r,cy+r)],fill=(22,18,34,255))
        if depth:
            d.line([cx-r*0.5,cy-r*0.4,cx,cy-r],fill=(255,130,50,200),width=4)  # rim lava
            d.line([cx,cy-r,cx+r*0.6,cy-r*0.3],fill=(120,90,160,160),width=3)
    return im

def build(t=0.0,depth=True,cam=0.0):
    """cam: spostamento camera; parallasse = cam*12/Z (1/Z vero)."""
    parts=[
        (layer_sky(depth),120,2.2),
        (volcano(150,560,330,300,(58,46,92) if depth else (70,58,100),depth=depth),80,1.6),
        (volcano(560,585,390,330,(44,34,72) if depth else (70,58,100),depth=depth),55,1.1),
        (tribune(depth),34,0.5),
        (moat(t,depth),20,0.25),
        (platform(depth),12,0.0),
        (foreground(depth),5,5.0),
    ]
    canvas=Image.new('RGB',(W,H),(10,8,26))
    shifts={}
    for (im,z,blur), (name,_) in zip(parts,LAYERS):
        shift=int(-cam*360/z) if depth else 0
        shifts[name]=shift
        layer=im.convert('RGBA').crop((80+shift,0,80+shift+W,H))
        if depth and blur>0: layer=layer.filter(ImageFilter.GaussianBlur(blur))  # DOF
        canvas.paste(layer,(0,0),layer)
    if depth:
        # braci foreground + vignetta + grade caldo/freddo
        d=ImageDraw.Draw(canvas,'RGBA')
        for _ in range(46):
            x=rng.random()*W; y=(rng.random()*H + t*36) % H; r=rng.random()*2.6+0.8
            d.ellipse([x-r,y-r,x+r,y+r],fill=(255,170,70,190))
        vig=Image.new('L',(W,H),0); vd=ImageDraw.Draw(vig)
        vd.ellipse([-W*0.35,-H*0.25,W*1.35,H*1.25],fill=255)
        vig=vig.filter(ImageFilter.GaussianBlur(90))
        dark=Image.new('RGB',(W,H),(6,4,18))
        canvas=Image.composite(canvas,dark,vig)
    return canvas,shifts

def metrics(im):
    a=np.asarray(im).astype(float)/255
    sat=(a.max(2)-a.min(2)).mean()
    grad=np.abs(np.diff(a.mean(2),axis=1)).mean()
    con=a.std()
    return {"saturazione":round(float(sat),4),"gradiente_dettaglio":round(float(grad),4),"contrasto":round(float(con),4)}

before,_=build(depth=False)
after,shifts=build(depth=True)
# parallasse misurata: spostamento strati cam -1 -> +1
_,s1=build(depth=True,cam=-1); _,s2=build(depth=True,cam=1)
par={k:abs(s2[k]-s1[k]) for k in s1}
sheet=Image.new('RGB',(W*2+16,H+44),(14,12,30))
sheet.paste(before,(0,44)); sheet.paste(after,(W+16,44))
d=ImageDraw.Draw(sheet)
d.text((18,14),"PRIMA: piatto, niente cue profondita",fill=(255,255,255))
d.text((W+34,14),"DOPO: 7 strati, parallasse 1/Z, DOF, foschia",fill=(255,220,120))
sheet.save(f"{OUT}/aion-graficasup4-ambienti-profondita-prima-dopo.png")
after.save(f"{OUT}/aion-graficasup4-ambienti-profondita-dopo.png")

# video 3s: camera laterale, parallasse reale, acqua/braci animate
frames=[]
for i in range(36):
    t=i/12; cam=math.sin(t/3*math.pi)*1.0
    f,_=build(t=t,depth=True,cam=cam)
    frames.append(f)
    if i%9==0: f.save(f"/tmp/gs4_{i//9}.png")
proc=subprocess.Popen(["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
    "-r","12","-i","-","-c:v","libx264","-pix_fmt","yuv420p","-crf","20",
    f"{OUT}/aion-graficasup4-ambienti-profondita-3s.mp4"],
    stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
for f in frames: proc.stdin.write(np.asarray(f).tobytes())
proc.stdin.close(); proc.wait()
contact=Image.new('RGB',(W*2,H//2),(14,12,30))
for i in range(4):
    im=Image.open(f"/tmp/gs4_{i}.png").resize((W//2,H//2))
    contact.paste(im,((i%2)*(W//2),(i//2)*(H//2)))
contact.save(f"{OUT}/aion-graficasup4-ambienti-profondita-contact.png")

diffs=[float(np.abs(np.asarray(frames[i]).astype(int)-np.asarray(frames[i-1]).astype(int)).mean()) for i in range(1,len(frames))]
mb,ma=metrics(before),metrics(after)
gate={
 "agente":"GraficaSup4 ambienti profondita superiore",
 "strati":[{"nome":n,"Z_m":z,"parallasse_px_cam2":par[n]} for n,z in LAYERS],
 "cue_profondita":["parallasse 1/Z 7 strati","prospettiva atmosferica tribune/vulcani",
   "DOF blur lontano 2.2px vicino 5px","occlusione foreground rocce",
   "scala prospettica pubblico e increspature","riflesso luna fossato","vignetta+grade"],
 "prima":mb,"dopo":ma,
 "motion_media":round(float(np.mean(diffs)),3),
 "frame_congelati":int(sum(1 for x in diffs if x<0.05)),
 "megalodonti":1,"testo":0,
 "video":"540x960 12fps nativi 3s",
 "gate":"PASS" if par["foreground_rocce"]>par["piattaforma"]>par["cielo_luna"] and ma["gradiente_dettaglio"]>mb["gradiente_dettaglio"] and sum(1 for x in diffs if x<0.05)==0 else "FAIL",
 "gap":"ambiente procedurale 2.5D a strati, non render 3D GLB; personaggi assenti in questa proof ambiente; benchmark film-3D resta FAIL finche sculpt/hero GPU"
}
json.dump(gate,open(f"{OUT}/aion-graficasup4-ambienti-profondita-gate.json","w"),indent=2,ensure_ascii=False)
print(json.dumps(gate,indent=2,ensure_ascii=False))
