#!/usr/bin/env python3
"""RenderProsp4: prospettive/profondita/sequenze originali CPU, zero GPU."""
import json, math, subprocess, random
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

W,H,FPS,N=540,960,24,72
OUT=Path.home()/"workspace/your_files"
rng=random.Random(20270102)
crowd=[(rng.uniform(-1,1),rng.uniform(0,1),rng.choice([(255,90,120),(80,220,255),(255,190,60),(150,255,140),(190,130,255)]),rng.uniform(0,6.28)) for _ in range(260)]
embers=[(rng.uniform(0,W),rng.uniform(0,H),rng.uniform(.4,1.6),rng.uniform(0,6.28)) for _ in range(90)]
stars=[(rng.uniform(0,W),rng.uniform(0,330),rng.uniform(.6,1.8)) for _ in range(110)]
_yy,_xx=np.mgrid[0:H,0:W]
TEX=np.random.default_rng(42).normal(0,4.2,(H,W,1))+((_xx//3+_yy//3)%2)[...,None]*3-1.5

def lerp(a,b,t): return a+(b-a)*t
def mix(c1,c2,t): return tuple(int(lerp(a,b,t)) for a,b in zip(c1,c2))

def poly(d,pts,fill,outline=None,width=1): d.polygon(pts,fill=fill,outline=outline,width=width)
def ell(d,box,fill,outline=None,width=1): d.ellipse(box,fill=fill,outline=outline,width=width)

def draw_aion(d,cx,base,h,jaw=0,lean=0):
    w=h*.42; top=base-h
    # criniera a ciocche
    pts=[]
    for i in range(25):
        a=math.pi*(i/24); r=h*.30*(1+.16*math.sin(i*2.7))
        pts.append((cx+lean+math.cos(a)*r,top+h*.24-math.sin(a)*r*.92))
    poly(d,pts,(245,165,25))
    # gambe/scarpe
    poly(d,[(cx-w*.28,base-h*.34),(cx-w*.05,base-h*.34),(cx-w*.10,base-8),(cx-w*.34,base-8)],(18,20,38))
    poly(d,[(cx+w*.05,base-h*.34),(cx+w*.30,base-h*.34),(cx+w*.38,base-8),(cx+w*.12,base-8)],(18,20,38))
    ell(d,[cx-w*.42,base-18,cx-w*.02,base],(8,8,16)); ell(d,[cx+w*.04,base-18,cx+w*.46,base],(8,8,16))
    # smoking
    poly(d,[(cx-w*.48,top+h*.38),(cx+w*.48,top+h*.38),(cx+w*.36,base-h*.28),(cx-w*.36,base-h*.28)],(22,26,52),(212,160,40),3)
    poly(d,[(cx-w*.20,top+h*.38),(cx+w*.20,top+h*.38),(cx,top+h*.72)],(245,242,230))
    poly(d,[(cx-9,top+h*.40),(cx+9,top+h*.40),(cx+5,top+h*.66),(cx,top+h*.72),(cx-5,top+h*.66)],(235,170,25))
    for yy in (.47,.55,.63): ell(d,[cx-3,top+h*yy,cx+3,top+h*yy+6],(90,55,10))
    # braccia
    d.line([(cx-w*.44,top+h*.42),(cx-w*.72,top+h*.62+lean)],fill=(22,26,52),width=int(h*.11))
    d.line([(cx+w*.44,top+h*.42),(cx+w*.70,top+h*.58-lean)],fill=(22,26,52),width=int(h*.11))
    ell(d,[cx-w*.82,top+h*.56+lean,cx-w*.60,top+h*.70+lean],(95,135,155))
    ell(d,[cx+w*.60,top+h*.52-lean,cx+w*.82,top+h*.66-lean],(95,135,155))
    # testa squalo
    hx=cx+lean; hy=top+h*.22
    ell(d,[hx-w*.38,hy-h*.20,hx+w*.38,hy+h*.20],(96,140,160),(55,85,105),3)
    poly(d,[(hx-w*.10,hy+h*.02),(hx+w*.48,hy+h*.08+jaw*8),(hx+w*.12,hy+h*.20+jaw*16),(hx-w*.22,hy+h*.15)],(115,158,175))
    # bocca/denti: esattamente 1 oro
    d.arc([hx-w*.05,hy+h*.03,hx+w*.42,hy+h*.22+jaw*18],15,105,fill=(35,25,35),width=4)
    for i,xx in enumerate(np.linspace(hx+w*.05,hx+w*.34,5)):
        col=(255,190,30) if i==2 else (250,250,240)
        poly(d,[(xx,hy+h*.14+jaw*10),(xx+7,hy+h*.14+jaw*10),(xx+3,hy+h*.19+jaw*10)],col)
    ell(d,[hx+w*.08,hy-h*.10,hx+w*.22,hy-h*.01],(255,180,40)); ell(d,[hx+w*.13,hy-h*.075,hx+w*.18,hy-h*.03],(20,15,20))
    d.line([(hx+w*.02,hy-h*.13),(hx+w*.27,hy-h*.09)],fill=(40,55,70),width=5)
    return (cx-w*.82,top,cx+w*.82,base)

def draw_rival(d,cx,base,h,recoil=0,shake=0):
    w=h*.52; top=base-h; cx+=recoil+shake
    # gambe/piedi
    poly(d,[(cx-w*.34,base-h*.30),(cx-w*.06,base-h*.30),(cx-w*.12,base-10),(cx-w*.42,base-10)],(52,38,34))
    poly(d,[(cx+w*.06,base-h*.30),(cx+w*.36,base-h*.30),(cx+w*.44,base-10),(cx+w*.14,base-10)],(52,38,34))
    ell(d,[cx-w*.50,base-24,cx-w*.04,base],(38,28,26)); ell(d,[cx+w*.06,base-24,cx+w*.52,base],(38,28,26))
    # braccia enormi
    d.line([(cx-w*.42,top+h*.34),(cx-w*.72,top+h*.66)],fill=(62,44,38),width=int(h*.15))
    d.line([(cx+w*.42,top+h*.34),(cx+w*.70,top+h*.60)],fill=(62,44,38),width=int(h*.15))
    ell(d,[cx-w*.86,top+h*.60,cx-w*.58,top+h*.76],(72,52,44)); ell(d,[cx+w*.56,top+h*.54,cx+w*.84,top+h*.70],(72,52,44))
    # torso/petto
    ell(d,[cx-w*.52,top+h*.24,cx+w*.52,base-h*.18],(66,47,40),(35,25,24),3)
    ell(d,[cx-w*.34,top+h*.34,cx+w*.34,top+h*.72],(176,138,105))
    d.arc([cx-w*.30,top+h*.36,cx+w*.02,top+h*.62],20,160,fill=(120,88,66),width=5)
    d.arc([cx-w*.02,top+h*.36,cx+w*.30,top+h*.62],20,160,fill=(120,88,66),width=5)
    # testa: occhio destro anatomico = sinistra spettatore, rosso; sinistro cicatrice
    hy=top+h*.16
    ell(d,[cx-w*.34,hy-h*.17,cx+w*.34,hy+h*.20],(76,55,46),(35,25,24),3)
    poly(d,[(cx-w*.30,hy-h*.10),(cx+w*.30,hy-h*.10),(cx+w*.22,hy-h*.01),(cx-w*.22,hy-h*.01)],(48,35,32))
    ell(d,[cx-w*.20,hy-h*.055,cx-w*.07,hy+h*.025],(255,35,35)); ell(d,[cx-w*.155,hy-h*.03,cx-w*.115,hy],(30,5,5))
    d.line([(cx+w*.08,hy-h*.06),(cx+w*.20,hy+h*.03)],fill=(205,170,150),width=4)
    d.line([(cx+w*.20,hy-h*.06),(cx+w*.08,hy+h*.03)],fill=(205,170,150),width=4)
    ell(d,[cx-w*.16,hy+h*.07,cx+w*.16,hy+h*.19],(128,96,78))
    d.arc([cx-w*.13,hy+h*.08,cx+w*.13,hy+h*.20],15,165,fill=(45,28,25),width=5)
    for xx in (cx-w*.08,cx+w*.05): poly(d,[(xx,hy+h*.155),(xx+10,hy+h*.155),(xx+5,hy+h*.11)],(245,240,220))
    return (cx-w*.86,top,cx+w*.84,base)

def frame(t,after=True):
    # sequenza: 0-1 faceoff, 1-2 ruggito, 2-3 affondo/recoil; camera dolly+pan
    ph=t/3
    zoom=lerp(1.0,1.13,ph) if after else 1.0
    pan=lerp(-14,16,ph) if after else 0
    img=Image.new('RGB',(W,H),(24,18,58)); d=ImageDraw.Draw(img,'RGBA')
    # cielo gradiente + stelle/luna (layer Z120, parallasse minima)
    for y in range(0,470):
        d.line([(0,y),(W,y)],fill=mix((18,16,64),(112,52,96),y/470))
    sx=pan*.06
    for x,y,r in stars: ell(d,[x+sx,y,x+sx+r,y+r],(255,240,200))
    ell(d,[420+sx,54,478+sx,112],(255,226,150)); ell(d,[404+sx,46,458+sx,104],(35,28,76))
    # vulcani Z80/55
    for cx,base,ww,hh,col,par in [(105,470,300,250,(54,38,66),.12),(455,470,330,300,(66,42,62),.20)]:
        cx+=pan*par
        poly(d,[(cx-ww/2,base),(cx-ww*.12,base-hh),(cx+ww*.14,base-hh),(cx+ww/2,base)],col)
        poly(d,[(cx-ww*.12,base-hh),(cx+ww*.14,base-hh),(cx+ww*.05,base-hh+34),(cx-ww*.03,base-hh+28)],(255,92,28))
        for k in range(4):
            x=cx-ww*.08+k*ww*.055
            d.line([(x,base-hh+25),(x+math.sin(k*2+t*2)*14,base-35)],fill=(255,120,25),width=5)
    # tribune prospettiche + pubblico scalato per fila Z34
    horizon=455
    poly(d,[(0,470),(W,470),(W,610),(0,610)],(38,30,66))
    for row in range(6):
        y=478+row*22; scale=.55+row*.13; off=pan*(.25+row*.05)
        d.line([(0,y+14),(W,y+14)],fill=(92,64,110),width=3)
        for j,(u,v,col,phz) in enumerate(crowd):
            if j%6!=row: continue
            x=W/2+u*(235+row*18)+off; bob=math.sin(t*7+phz)*3*scale if after else 0
            r=7*scale
            ell(d,[x-r,y-r+bob,x+r,y+r+bob],col)
            ell(d,[x-r*.35,y-r*.35+bob,x-r*.05,y-r*.05+bob],(20,18,28))
            ell(d,[x+r*.08,y-r*.35+bob,x+r*.38,y-r*.05+bob],(20,18,28))
    # fossato turchese ellittico + esattamente 1 megalodonte
    ell(d,[-70,585,W+70,790],(12,150,165)); ell(d,[-45,600,W+45,775],(20,190,198))
    for k in range(7):
        y=625+k*20; d.arc([-30+pan*.5,y-28,W+30+pan*.5,y+42],15,165,fill=(150,245,245),width=2)
    finx=252+math.sin(t*1.7)*18+pan*.55
    poly(d,[(finx,650),(finx+28,606),(finx+48,652)],(48,78,96),(180,240,240),2)
    # piattaforma: prospettiva 1 punto, lastre radiali convergenti
    vp=(W/2+pan*.35,horizon+105)
    poly(d,[(35,690),(W-35,690),(W+90,H),(-90,H)],(48,42,58))
    if after:
        for i in range(-8,9):
            x=W/2+i*72+pan
            d.line([vp,(x,H)],fill=(105,88,105),width=3)
        for k in range(7):
            y=690+(k/6)**1.65*270
            d.line([(0,y),(W,y)],fill=(112,92,108),width=3)
        # crepe lava prospettiche
        for i in range(9):
            x0=40+i*58+pan; pts=[(x0,720+((i*37)%70))]
            for s in range(4): pts.append((pts[-1][0]+math.sin(i+s*2)*24,pts[-1][1]+48))
            d.line(pts,fill=(255,105,22),width=4)
    else:
        for y in range(720,H,55): d.line([(0,y),(W,y)],fill=(90,80,95),width=3)
    ell(d,[55,672,W-55,742],(70,58,76),(235,170,45),4)
    # ombre contatto ancorate
    base=858
    ell(d,[72,base-16,238,base+18],(0,0,0,105)); ell(d,[318,base-18,522,base+20],(0,0,0,115))
    # azioni sequenziali
    roar=math.exp(-((t-1.45)**2)/.16); lunge=math.exp(-((t-2.45)**2)/.10)
    jaw=max(roar,lunge)
    aion_h=260*zoom; rival_h=420*zoom  # rapporto 1,615
    abox=draw_rival(d,408+pan*.75,base,rival_h,recoil=26*lunge,shake=math.sin(t*45)*3*lunge)
    bbox=draw_aion(d,150+pan*.8+34*lunge,base,aion_h,jaw=jaw,lean=10*lunge)
    # anelli ruggito oro in prospettiva ellittica
    if after and roar>.08:
        for k in range(3):
            r=(30+k*26)*(0.7+roar*.7)
            d.ellipse([232+pan*.8-r,585-r*.62,232+pan*.8+r,585+r*.62],outline=(255,190,35,int(220*roar)),width=6)
    # braci foreground + rocce DOF
    if after:
        for x,y,r,phz in embers:
            yy=(y-t*55*r)%H; xx=x+math.sin(t*2+phz)*12+pan*r*.25
            ell(d,[xx-r,yy-r,xx+r,yy+r],(255,150,35))
        fg=Image.new('RGBA',(W,H),(0,0,0,0)); fd=ImageDraw.Draw(fg)
        poly(fd,[(-30,H),(0,842),(95,900),(150,H)],(24,20,34,235))
        poly(fd,[(W+30,H),(W,828),(445,905),(390,H)],(24,20,34,235))
        img=Image.alpha_composite(img.convert('RGBA'),fg.filter(ImageFilter.GaussianBlur(5))).convert('RGB')
        # texture materiale statica deterministica (basalto/pelo/grana), niente flicker
        arr=np.asarray(img).astype(np.float32)
        img=Image.fromarray(np.clip(arr+TEX,0,255).astype(np.uint8))
        # finishing: saturazione/contrasto/nitidezza leggera
        img=ImageEnhance.Color(img).enhance(1.22); img=ImageEnhance.Contrast(img).enhance(1.08)
        img=img.filter(ImageFilter.UnsharpMask(radius=2,percent=85,threshold=2))
    return img,bbox,abox

def metrics(im):
    a=np.asarray(im).astype(np.float32)/255
    mx,mn=a.max(2),a.min(2); sat=np.where(mx==0,0,(mx-mn)/np.maximum(mx,1e-6)).mean()
    gray=a.mean(2); grad=(np.abs(np.diff(gray,axis=1)).mean()+np.abs(np.diff(gray,axis=0)).mean())/2
    return float(sat),float(grad),float(gray.std())

frames=[]; boxes=[]
for i in range(N):
    im,b,a=frame(i/FPS,True); frames.append(im); boxes.append((b,a))
before,_ ,_=frame(1.45,False); after,bb,aa=frame(1.45,True)
sheet=Image.new('RGB',(W*2,H),(10,10,18)); sheet.paste(before,(0,0)); sheet.paste(after,(W,0))
sheet.save(OUT/'aion-renderprosp4-prima-dopo.png')
contact=Image.new('RGB',(W*3,480),(10,10,18))
for j,idx in enumerate([0,18,35,48,59,71]):
    contact.paste(frames[idx].resize((270,480)),((j%3)*270,(j//3)*480) if False else (j*270,0)) if False else None
contact=Image.new('RGB',(270*6,480),(10,10,18))
for j,idx in enumerate([0,18,35,48,59,71]): contact.paste(frames[idx].resize((270,480)),(j*270,0))
contact.save(OUT/'aion-renderprosp4-contact.png')
# video pipe, frame in memoria (tmp pieno)
cmd=['ffmpeg','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','19','-movflags','+faststart',str(OUT/'aion-renderprosp4-sequenza-3s.mp4')]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
for im in frames: p.stdin.write(np.asarray(im).tobytes())
p.stdin.close(); p.wait()
diffs=[float(np.abs(np.asarray(frames[i]).astype(int)-np.asarray(frames[i-1]).astype(int)).mean()) for i in range(1,N)]
mb,ma=metrics(before),metrics(after)
gate={
 'render':'CPU procedurale originale 540x960, 72 frame nativi 24fps, 3s',
 'prospettiva':'1 punto fuga, lastre radiali convergenti, scale pubblico per fila, fossato ellittico',
 'profondita':'7 layer Z120/80/55/34/20/12/5 parallasse 1/Z, DOF foreground blur 5px, ombre contatto',
 'sequenza':'faceoff -> ruggito anelli oro -> affondo/morso -> recoil rivale, camera dolly+pan unica',
 'saturazione_prima_dopo':[round(mb[0],4),round(ma[0],4)],
 'dettaglio_gradiente_prima_dopo':[round(mb[1],4),round(ma[1],4)],
 'contrasto_prima_dopo':[round(mb[2],4),round(ma[2],4)],
 'motion_media':round(float(np.mean(diffs)),3),'frozen':int(sum(x<0.05 for x in diffs)),
 'scala_rivale_aion':round(420/260,3),'megalodonte':1,'dente_oro_aion':1,
 'occhio_rosso':'solo destro anatomico rivale, sinistro cicatrice',
 'benchmark_mechacat':{'sat':0.337,'gradiente':0.0562,'contrasto':0.155},
 'gate_pixel':'PASS' if ma[0]>=.30 and ma[1]>=.025 and ma[2]>=.14 and sum(x<0.05 for x in diffs)==0 else 'FAIL',
 'monitor_film3d':'FAIL onesto: personaggi stilizzati 2.5D, non sculpt/rig film-3D'
}
(OUT/'aion-renderprosp4-gate.json').write_text(json.dumps(gate,indent=2,ensure_ascii=False))
(OUT/'aion-renderprosp4-report.md').write_text('# RenderProsp4\n\n'+json.dumps(gate,indent=2,ensure_ascii=False)+'\n')
print(json.dumps(gate,indent=2,ensure_ascii=False))
